from decimal import Decimal, InvalidOperation
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from core.decorators import role_required, plan_feature_required
from core.utils import filter_by_business, get_business
from inventory.models import Product, Batch
from .utils import get_smart_insights, get_demand_forecasts, send_alert_notifications, get_dynamic_price

@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
@plan_feature_required('has_smart_insights')
def insights(request):
    business = get_business(request)
    insights_data = get_smart_insights(request, business)
    forecasts = get_demand_forecasts(business)
    
    # Filter products for UI selections
    products = filter_by_business(Product.objects.filter(item_type='PRODUCT'), request)

    # Real rolling 4-week actual demand from InvoiceItem (0 when fresh/no sales)
    import json
    from billing.models import Invoice, InvoiceItem
    from django.db.models import Sum
    now_dt = timezone.now()
    actual_weekly_demand = []
    for weeks_ago in range(3, -1, -1):
        end_dt = now_dt - timedelta(days=weeks_ago * 7)
        start_dt = end_dt - timedelta(days=7)
        period_invoices = filter_by_business(
            Invoice.objects.filter(date__gte=start_dt, date__lt=end_dt),
            request,
        )
        qty_sum = (
            InvoiceItem.objects.filter(invoice__in=period_invoices)
            .aggregate(total=Sum('quantity'))['total']
            or 0
        )
        actual_weekly_demand.append(int(qty_sum))

    weekly_forecast_base = sum(float(f.get('avg_daily_sales', 0) or 0) * 7.0 for f in forecasts)
    current_wk_val = actual_weekly_demand[-1] if actual_weekly_demand else 0
    forecast_weekly_demand = [
        None,
        None,
        None,
        current_wk_val,
        round(weekly_forecast_base),
        round(weekly_forecast_base),
        round(weekly_forecast_base),
        round(weekly_forecast_base),
    ]
    
    context = {
        'business': business,
        'alerts': insights_data['alerts'],
        'sales_performance': insights_data['sales_performance'],
        'top_sellers': insights_data['top_sellers'],
        'slow_movers': insights_data['slow_movers'],
        'dead_stock': insights_data['dead_stock'],
        'forecasts': forecasts,
        'products': products,
        'actual_weekly_demand': json.dumps(actual_weekly_demand),
        'forecast_weekly_demand': json.dumps(forecast_weekly_demand),
    }
    return render(request, 'intelligence/insights.html', context)

@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
@plan_feature_required('has_batch_tracking')
def batches_list(request):
    business = get_business(request)
    batches = filter_by_business(Batch.objects.all(), request).order_by('expiry_date')
    products = list(filter_by_business(Product.objects.filter(item_type='PRODUCT'), request).order_by('name'))

    from django.db.models import Sum
    batched_map = dict(
        Batch.objects.filter(business=business, product__in=products)
        .values_list('product_id')
        .annotate(total_batched=Sum('stock_quantity'))
    )
    for p in products:
        batched = int(batched_map.get(p.id) or 0)
        p.batched_stock = batched
        p.unbatched_stock = max(0, int(p.stock_quantity or 0) - batched)
    
    from datetime import date, timedelta
    today = date.today()
    expiry_threshold = today + timedelta(days=business.expiry_alert_days)
    
    context = {
        'business': business,
        'batches': batches,
        'products': products,
        'today': today,
        'expiry_threshold': expiry_threshold
    }
    return render(request, 'intelligence/batches.html', context)

def _validate_batch_fields(business, product, batch_num, mfg_raw, exp_raw, stock_raw, price_raw=None, allow_zero=False, exclude_batch_id=None):
    from datetime import date
    from decimal import Decimal, InvalidOperation
    if not batch_num:
        return None, 'Batch number is required.'

    exp_date = None
    if exp_raw and str(exp_raw).strip():
        try:
            exp_date = date.fromisoformat(str(exp_raw).strip())
        except ValueError:
            return None, 'Invalid expiry date format.'

    mfg_date = None
    if mfg_raw and str(mfg_raw).strip():
        try:
            mfg_date = date.fromisoformat(str(mfg_raw).strip())
        except ValueError:
            return None, 'Invalid manufacture date format.'
        if exp_date and exp_date <= mfg_date:
            return None, 'Expiry date must be after manufacture date.'

    if exp_date and exp_date < date.today():
        return None, 'Expiry date cannot be in the past.'

    try:
        stock_qty = Decimal(str(stock_raw)).quantize(Decimal('0.001'))
    except (InvalidOperation, TypeError, ValueError):
        return None, 'Stock quantity must be a valid number.'

    if allow_zero and stock_qty < 0:
        return None, 'Stock quantity cannot be negative.'
    if not allow_zero and stock_qty <= 0:
        return None, 'Initial batch stock quantity must be greater than 0.'

    selling_price = None
    if price_raw is not None and str(price_raw).strip() != '':
        try:
            selling_price = Decimal(str(price_raw).strip()).quantize(Decimal('0.01'))
        except (InvalidOperation, ValueError):
            return None, 'Selling price must be a valid number.'
        if selling_price < 0:
            return None, 'Selling price cannot be negative.'

    dup_qs = Batch.objects.filter(business=business, product=product, batch_number__iexact=batch_num)
    if exclude_batch_id:
        dup_qs = dup_qs.exclude(id=exclude_batch_id)
    if dup_qs.exists():
        return None, f"Batch number '{batch_num}' already exists for '{product.name}'."

    from django.db.models import Sum
    other_batched_qs = Batch.objects.filter(business=business, product=product)
    if exclude_batch_id:
        other_batched_qs = other_batched_qs.exclude(id=exclude_batch_id)
    other_batched = Decimal(str(other_batched_qs.aggregate(total=Sum('stock_quantity'))['total'] or 0)).quantize(Decimal('0.001'))
    product_stock = max(Decimal('0.000'), Decimal(str(product.stock_quantity or 0)).quantize(Decimal('0.001')))
    available_to_batch = max(Decimal('0.000'), product_stock - other_batched)
    if stock_qty > available_to_batch:
        return None, f"Cannot exceed product stock ({product_stock}). Unbatched stock available: {available_to_batch}."

    return {'mfg_date': mfg_date, 'exp_date': exp_date, 'stock_qty': stock_qty, 'selling_price': selling_price}, None


@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
@plan_feature_required('has_batch_tracking')
def add_batch(request):
    if request.method == 'POST':
        try:
            business = get_business(request)
            product_id = request.POST.get('product_id')
            if not product_id:
                return JsonResponse({'status': 'error', 'message': 'Please select a product.'})
            product = get_object_or_404(filter_by_business(Product.objects.filter(item_type='PRODUCT'), request), id=product_id)

            batch_num = request.POST.get('batch_number', '').strip()
            parsed, err = _validate_batch_fields(
                business, product, batch_num,
                request.POST.get('manufacture_date'),
                request.POST.get('expiry_date'),
                request.POST.get('stock_quantity', 0),
                price_raw=request.POST.get('selling_price'),
                allow_zero=False,
            )
            if err:
                return JsonResponse({'status': 'error', 'message': err})

            batch = Batch.objects.create(
                business=business,
                product=product,
                batch_number=batch_num,
                manufacture_date=parsed['mfg_date'],
                expiry_date=parsed['exp_date'],
                stock_quantity=parsed['stock_qty'],
                initial_quantity=parsed['stock_qty'],
                selling_price=parsed['selling_price'],
            )

            return JsonResponse({'status': 'success', 'batch_id': batch.id})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})

    return JsonResponse({'status': 'error', 'message': 'Invalid method.'})


@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
@plan_feature_required('has_batch_tracking')
def edit_batch(request, batch_id):
    if request.method == 'POST':
        try:
            business = get_business(request)
            batch = get_object_or_404(filter_by_business(Batch.objects.all(), request), id=batch_id)
            product = batch.product
            batch_num = request.POST.get('batch_number', '').strip()

            parsed, err = _validate_batch_fields(
                business, product, batch_num,
                request.POST.get('manufacture_date'),
                request.POST.get('expiry_date'),
                request.POST.get('stock_quantity', batch.stock_quantity),
                price_raw=request.POST.get('selling_price'),
                allow_zero=True,
                exclude_batch_id=batch.id,
            )
            if err:
                return JsonResponse({'status': 'error', 'message': err})

            old_stock = Decimal(str(batch.stock_quantity or 0))
            old_initial = Decimal(str(batch.initial_quantity or 0))
            no_sales_yet = (old_stock == old_initial)

            batch.batch_number = batch_num
            batch.manufacture_date = parsed['mfg_date']
            batch.expiry_date = parsed['exp_date']
            batch.stock_quantity = parsed['stock_qty']
            batch.selling_price = parsed['selling_price']
            if no_sales_yet or parsed['stock_qty'] > old_initial:
                batch.initial_quantity = parsed['stock_qty']
            batch.save()

            return JsonResponse({'status': 'success', 'batch_id': batch.id})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})

    return JsonResponse({'status': 'error', 'message': 'Invalid method.'})


@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
@plan_feature_required('has_batch_tracking')
def delete_batch(request, batch_id):
    if request.method == 'POST':
        try:
            batch = get_object_or_404(filter_by_business(Batch.objects.all(), request), id=batch_id)
            batch.delete()

            return JsonResponse({'status': 'success'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})

    return JsonResponse({'status': 'error', 'message': 'Invalid method.'})

@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
def edit_settings(request):
    business = get_business(request)
    plan = business.effective_plan
    
    if request.method == 'POST':
        try:
            # Check features allowed by the active plan
            has_smart_insights = plan.has_smart_insights if plan else False
            has_forecasting = plan.has_forecasting if plan else False
            has_dynamic_pricing = plan.has_dynamic_pricing if plan else False
            has_batch_tracking = plan.has_batch_tracking if plan else False
            
            # Update only enabled features according to plan limits
            if has_smart_insights:
                business.smart_insights_enabled = request.POST.get('smart_insights') == 'on'
            else:
                business.smart_insights_enabled = False
                
            if has_forecasting:
                business.forecasting_enabled = request.POST.get('forecasting') == 'on'
            else:
                business.forecasting_enabled = False
                
            if has_dynamic_pricing:
                business.dynamic_pricing_enabled = request.POST.get('dynamic_pricing') == 'on'
            else:
                business.dynamic_pricing_enabled = False
                
            if has_batch_tracking:
                business.batch_tracking_enabled = request.POST.get('batch_tracking') == 'on'
            else:
                business.batch_tracking_enabled = False
            
            business.gst_enabled = request.POST.get('gst_enabled') == 'on'
            business.einvoice_enabled = request.POST.get('einvoice_enabled') == 'on'
            business.city = (request.POST.get('city') or '').strip()[:100]
            business.pincode = (request.POST.get('pincode') or '').strip()[:10]
            business.state_code = (request.POST.get('state_code') or '').strip()[:5]
            business.low_stock_alerts_enabled = request.POST.get('low_stock_alerts_enabled') == 'on'
            
            if has_batch_tracking:
                business.expiry_alert_days = int(request.POST.get('expiry_alert_days', 30))
            
            if has_dynamic_pricing:
                business.pricing_low_stock_percent = float(request.POST.get('pricing_low_stock_percent', 10))
                business.pricing_high_demand_percent = float(request.POST.get('pricing_high_demand_percent', 15))
                business.pricing_clearance_percent = float(request.POST.get('pricing_clearance_percent', 20))
            
            business.save()
            messages.success(request, "Intelligence settings updated successfully!")
            return redirect('intelligence_settings')
        except Exception as e:
            messages.error(request, f"Error updating settings: {str(e)}")
            
    from django.utils import timezone
    from core.models import UserProfile
    cashier_count = UserProfile.objects.filter(business=business, role='CASHIER').count() if business else 0
    max_cashiers = plan.max_cashiers if plan else 0
    remaining_cashiers = None if max_cashiers == -1 else max(0, max_cashiers - cashier_count)
    cashier_percent = 0
    if max_cashiers and max_cashiers > 0:
        cashier_percent = min(100, int((cashier_count / max_cashiers) * 100))

    days_remaining = 0
    if business and business.subscription_end_date:
        end_local_date = timezone.localdate(business.subscription_end_date)
        days_remaining = max(0, (end_local_date - timezone.localdate()).days)

    products_count = filter_by_business(Product.objects.all(), request).count() if business else 0

    return render(request, 'intelligence/settings.html', {
        'business': business,
        'cashier_count': cashier_count,
        'max_cashiers': max_cashiers,
        'remaining_cashiers': remaining_cashiers,
        'cashier_percent': cashier_percent,
        'days_remaining': days_remaining,
        'products_count': products_count,
    })

@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
def trigger_notifications(request):
    if request.method == 'POST':
        business = get_business(request)
        if not business.email:
            return JsonResponse({'status': 'error', 'message': 'Please configure a valid shop email in Business settings.'})
            
        success = send_alert_notifications(business)
        if success:
            return JsonResponse({'status': 'success', 'message': f'Alert summary digest emailed successfully to {business.email}.'})
        else:
            return JsonResponse({'status': 'error', 'message': 'Failed to dispatch email. No active warnings found or mail server offline.'})
            
    return JsonResponse({'status': 'error', 'message': 'Invalid method.'})

@login_required(login_url='/accounts/login/')
def api_get_notifications(request):
    """
    Returns the real-time operational alerts (low stock, expiring soon) 
    for the global notification dropdown panel.
    """
    # 1. Super Admins receive system-wide operational alerts (pending payments, demo requests)
    if hasattr(request.user, 'profile') and request.user.profile.role == 'SUPER_ADMIN':
        from core.models import SubscriptionPayment, DemoRequest
        from .models import DismissedAlert
        dismissed_keys = set(DismissedAlert.objects.filter(business=None).values_list('alert_key', flat=True))
        alerts = []
        
        # Pending payments
        pending_payments = SubscriptionPayment.objects.filter(status='PENDING')
        for p in pending_payments:
            key = f"pending_pay_{p.id}"
            if key not in dismissed_keys:
                alerts.append({
                    'type': 'PENDING_PAYMENT',
                    'title': 'Pending UPI Verification',
                    'message': f"Business '{p.business.name}' submitted UTR: {p.upi_utr_number} for Rs. {p.amount}",
                    'key': key,
                    'badge_color': 'bg-amber-100 text-amber-700',
                    'redirect_url': '/super-admin/'
                })
            
        # Pending demo requests
        pending_demos = DemoRequest.objects.filter(status='PENDING')
        for d in pending_demos:
            key = f"pending_demo_{d.id}"
            if key not in dismissed_keys:
                alerts.append({
                    'type': 'PENDING_DEMO',
                    'title': 'Pending Demo Request',
                    'message': f"Business '{d.business_name}' by '{d.owner_name}' is requesting 3-day access.",
                    'key': key,
                    'badge_color': 'bg-indigo-100 text-indigo-700',
                    'redirect_url': '/super-admin/demo-requests/'
                })
            
        return JsonResponse({'status': 'success', 'count': len(alerts), 'alerts': alerts})
        
    # 2. Regular Admins (Shop Owners) receive catalog and inventory alerts
    business = get_business(request)
    if not business:
        return JsonResponse({'status': 'error', 'message': 'No active business.'})
        
    insights = get_smart_insights(request, business)
    alerts = insights.get('alerts', [])
    
    return JsonResponse({'status': 'success', 'count': len(alerts), 'alerts': alerts})

@login_required(login_url='/accounts/login/')
def api_dismiss_alert(request):
    if request.method == 'POST':
        import json
        try:
            data = json.loads(request.body)
            alert_key = data.get('alert_key')
            business = get_business(request)
            if alert_key:
                if hasattr(request.user, 'profile') and request.user.profile.role == 'SUPER_ADMIN':
                    from .models import DismissedAlert
                    DismissedAlert.objects.get_or_create(business=None, alert_key=alert_key)
                    return JsonResponse({'status': 'success'})
                from .models import DismissedAlert
                DismissedAlert.objects.get_or_create(business=business, alert_key=alert_key)
                return JsonResponse({'status': 'success'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Invalid request'})

# AI Chatbot API Endpoints
from django.utils import timezone
from datetime import timedelta
import json
from .models import ChatSession, ChatMessage
from .chatbot_engine import route_chatbot_query

def _is_ai_assistant_allowed(request):
    profile = getattr(request.user, 'profile', None)
    if profile and profile.role == 'SUPER_ADMIN':
        return True
    business = get_business(request)
    plan = getattr(business, 'effective_plan', None) if business else None
    if not plan:
        return False
    return plan.name.strip().lower() != 'basic'

@login_required(login_url='/accounts/login/')
def chat_sessions_list(request):
    """
    Returns the list of active chat sessions for the logged-in user under their business.
    """
    if not _is_ai_assistant_allowed(request):
        return JsonResponse({'status': 'error', 'message': 'RetailPos AI Assistant is not included in the Basic plan.'}, status=403)
    business = get_business(request)
    if not business and hasattr(request.user, 'profile') and request.user.profile.role == 'SUPER_ADMIN':
        from core.models import Business
        business = Business.objects.first()
    sessions = ChatSession.objects.filter(business=business, user=request.user).order_by('-created_at')
    
    session_list = []
    for s in sessions[:10]: # Return top 10 conversations
        session_list.append({
            'id': s.id,
            'title': s.title,
            'created_at': s.created_at.strftime('%Y-%m-%d %H:%M')
        })
    return JsonResponse({'status': 'success', 'sessions': session_list})

@login_required(login_url='/accounts/login/')
def chat_session_messages(request, session_id):
    """
    Returns the message history for a specific chat session thread.
    """
    if not _is_ai_assistant_allowed(request):
        return JsonResponse({'status': 'error', 'message': 'RetailPos AI Assistant is not included in the Basic plan.'}, status=403)
    business = get_business(request)
    if not business and hasattr(request.user, 'profile') and request.user.profile.role == 'SUPER_ADMIN':
        from core.models import Business
        business = Business.objects.first()
    session = get_object_or_404(ChatSession, id=session_id, business=business, user=request.user)
    
    messages = session.messages.all().order_by('timestamp')
    msg_list = []
    for m in messages:
        msg_list.append({
            'sender': m.sender,
            'message': m.message,
            'is_system_data': m.is_system_data,
            'data_payload': m.data_payload,
            'timestamp': m.timestamp.strftime('%H:%M')
        })
    return JsonResponse({'status': 'success', 'messages': msg_list})

@login_required(login_url='/accounts/login/')
def post_chat_message(request):
    """
    Submit a message to the chatbot. If no active session is selected, starts a new thread.
    """
    if request.method == 'POST':
        if not _is_ai_assistant_allowed(request):
            return JsonResponse({'status': 'error', 'message': 'RetailPos AI Assistant is not included in the Basic plan. Please upgrade to Standard or Premium.'}, status=403)
        try:
            business = get_business(request)
            if not business and hasattr(request.user, 'profile') and request.user.profile.role == 'SUPER_ADMIN':
                from core.models import Business
                business = Business.objects.first()
            data = json.loads(request.body)
            user_msg = data.get('message', '').strip()
            session_id = data.get('session_id')
            
            if not user_msg:
                return JsonResponse({'status': 'error', 'message': 'Message body cannot be empty.'})
                
            # Rate limiting: Max 30 messages/minute per user
            one_minute_ago = timezone.now() - timedelta(minutes=1)
            recent_count = ChatMessage.objects.filter(
                session__user=request.user,
                timestamp__gte=one_minute_ago,
                sender='USER'
            ).count()
            
            if recent_count >= 30:
                return JsonResponse({
                    'status': 'error', 
                    'message': '⚠️ Rate limit exceeded. Please wait a moment before sending more messages.'
                })
            
            # Resolve or create ChatSession
            if session_id:
                session = get_object_or_404(ChatSession, id=session_id, business=business, user=request.user)
            else:
                title = user_msg[:30] + '...' if len(user_msg) > 30 else user_msg
                session = ChatSession.objects.create(
                    business=business,
                    user=request.user,
                    title=title
                )
                
            # 1. Save User query to DB
            ChatMessage.objects.create(
                session=session,
                sender='USER',
                message=user_msg
            )
            
            # 2. Process using Cognitive Query intent engine
            response_data = route_chatbot_query(request.user, business, user_msg)
            
            # 3. Save AI Response to DB
            ChatMessage.objects.create(
                session=session,
                sender='AI',
                message=response_data['message'],
                is_system_data=response_data.get('is_system_data', False),
                data_payload=response_data.get('data_payload')
            )
            
            return JsonResponse({
                'status': 'success',
                'session_id': session.id,
                'session_title': session.title,
                'message': response_data['message'],
                'is_system_data': response_data.get('is_system_data', False),
                'data_payload': response_data.get('data_payload'),
                'suggestions': response_data.get('suggestions', ["Today's sales", "Low stock products"]),
                'timestamp': timezone.now().strftime('%H:%M')
            })
            
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
            
    return JsonResponse({'status': 'error', 'message': 'Invalid method.'})

