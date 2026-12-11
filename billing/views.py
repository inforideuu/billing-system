from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.db import transaction
from django.db.models import F, Q
from decimal import Decimal
import json
from inventory.models import Product, Category, PurchaseItem
from .models import Customer, Invoice, InvoiceItem
from django.contrib.auth.decorators import login_required
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings
from django.utils import timezone
from core.utils import filter_by_business, get_business, split_gst_components, is_inter_state_gst
from core.decorators import role_required, plan_feature_required
from .models import Customer, Invoice, InvoiceItem, FestivalOffer, Quotation, QuotationItem, CreditNote, CreditNoteItem, StockFifoAllocation
from django.contrib import messages
from django.shortcuts import redirect

@login_required(login_url='/accounts/login/')
@role_required(['ADMIN', 'CASHIER'])
def pos(request):
    # Fetch all products to display in the POS catalog
    try:
        business = get_business(request)
        products = filter_by_business(Product.objects.all(), request)
        from datetime import date
        from intelligence.utils import get_dynamic_price
        for product in products:
            if product.item_type == 'PRODUCT':
                dyn_price, is_active, reason = get_dynamic_price(product, business)
                product.original_price = float(product.price)
                product.dynamic_price = dyn_price
                product.is_dynamic_active = is_active
                product.dynamic_reason = reason
                active_batches = product.batches.filter(
                    Q(expiry_date__isnull=True) | Q(expiry_date__gt=date.today()),
                    stock_quantity__gt=0,
                ).order_by(F('expiry_date').asc(nulls_last=True), 'created_at', 'id')
                fallback_price = float(dyn_price if is_active else product.price)
                batch_list = list(active_batches)
                product.fifo_batches_json = json.dumps([
                    {
                        'batch_number': b.batch_number,
                        'qty': float(b.stock_quantity),
                        'price': float(b.selling_price) if b.selling_price is not None else fallback_price,
                    }
                    for b in batch_list
                ])
                if product.batches.exists():
                    product.available_stock = sum(float(b.stock_quantity) for b in batch_list)
                else:
                    product.available_stock = max(0.0, float(product.stock_quantity or 0))
                if batch_list and batch_list[0].selling_price is not None:
                    product.display_price = float(batch_list[0].selling_price)
                else:
                    product.display_price = float(dyn_price if is_active else product.price)
            else:
                product.original_price = float(product.price)
                product.dynamic_price = float(product.price)
                product.display_price = float(product.price)
                product.is_dynamic_active = False
                product.dynamic_reason = "Base Price"
                product.fifo_batches_json = '[]'
                product.available_stock = None
    except Exception:
        # Fallback dummy data if DB not ready
        products = [
            {'id': 1, 'name': 'Wireless Mouse', 'price': 25.00, 'gst_rate': 18.00, 'is_dynamic_active': False, 'original_price': 25.00, 'dynamic_price': 25.00, 'dynamic_reason': 'Base'},
            {'id': 2, 'name': 'Mechanical Keyboard', 'price': 120.00, 'gst_rate': 18.00, 'is_dynamic_active': False, 'original_price': 120.00, 'dynamic_price': 120.00, 'dynamic_reason': 'Base'},
            {'id': 3, 'name': 'USB-C Cable', 'price': 15.00, 'gst_rate': 5.00, 'is_dynamic_active': False, 'original_price': 15.00, 'dynamic_price': 15.00, 'dynamic_reason': 'Base'},
            {'id': 4, 'name': 'HD Monitor', 'price': 300.00, 'gst_rate': 28.00, 'is_dynamic_active': False, 'original_price': 300.00, 'dynamic_price': 300.00, 'dynamic_reason': 'Base'},
        ]
        
    context = {
        'products': products,
        'offers': get_active_offers_data(request),
        'gst_enabled': business.gst_enabled if business else True,
    }
    return render(request, 'billing/pos.html', context)

def get_active_offers_data(request):
    business = get_business(request)
    if not business or not business.festival_offer_enabled:
        return []
    
    now = timezone.now()
    offers = FestivalOffer.objects.filter(
        business=business,
        is_active=True,
        start_date__lte=now,
        end_date__gte=now
    ).order_by('-priority', '-discount_value')
    
    offer_list = []
    for offer in offers:
        offer_list.append({
            'id': offer.id,
            'name': offer.name,
            'priority': offer.priority,
            'discount_type': offer.discount_type,
            'discount_value': float(offer.discount_value),
            'apply_to_all': offer.apply_to_all,
            'product_ids': list(offer.products.values_list('id', flat=True)),
            'category_ids': list(offer.categories.values_list('id', flat=True))
        })
    return offer_list

@login_required(login_url='/accounts/login/')
@role_required(['ADMIN', 'CASHIER'])
def customer_list(request):
    try:
        from django.db.models import Count, Sum, Max
        customers = filter_by_business(Customer.objects.all(), request).annotate(
            invoices_count=Count('invoice', distinct=True),
            total_spent=Sum('invoice__total_amount'),
            last_invoice_date=Max('invoice__date')
        ).order_by('name')
    except Exception:
        customers = []
    return render(request, 'billing/customers.html', {'customers': customers})

@login_required(login_url='/accounts/login/')
@role_required(['ADMIN', 'CASHIER'])
def customer_invoices_api(request, pk):
    customer = get_object_or_404(filter_by_business(Customer.objects.all(), request), pk=pk)
    invoices = filter_by_business(Invoice.objects.filter(customer=customer), request).prefetch_related('items__product').order_by('-date')
    inv_list = []
    total_spent = 0.0
    for inv in invoices:
        total_spent += float(inv.total_amount or 0)
        items_summary = ", ".join(f"{it.display_name} x{it.quantity}" for it in inv.items.all())
        inv_list.append({
            'id': inv.id,
            'date': inv.date.strftime('%d %b %Y, %H:%M'),
            'payment_method': inv.payment_method,
            'status': inv.status,
            'gst_amount': f"{float(inv.gst_amount or 0):.2f}",
            'total_amount': f"{float(inv.total_amount or 0):.2f}",
            'items_summary': items_summary or '—',
            'invoice_url': f"/billing/invoice/{inv.id}/",
        })
    return JsonResponse({
        'status': 'success',
        'customer': {
            'id': customer.id,
            'name': customer.name,
            'phone': customer.phone or '—',
            'email': customer.email or '—',
            'gstin': customer.gstin or '—',
            'invoices_count': len(inv_list),
            'total_spent': f"{total_spent:.2f}",
        },
        'invoices': inv_list,
    })

@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
def sales_history(request):
    business = get_business(request)
    plan = getattr(business, 'subscription_plan', None) if business else None
    if not plan or plan.name.strip().lower() != 'basic':
        messages.info(request, "Sales & Products Sold is only for the Basic plan. Use Ledger & Analytics for detailed reports.")
        return redirect('reports')
    from django.db.models import Sum
    invoices = filter_by_business(Invoice.objects.select_related('customer').all(), request).order_by('-date')
    agg = invoices.aggregate(
        till_now_revenue=Sum('total_amount'),
        total_gst=Sum('gst_amount'),
    )
    till_now_revenue = float(agg['till_now_revenue'] or 0.0)
    total_gst = float(agg['total_gst'] or 0.0)
    cash_collected = float(invoices.filter(payment_method='CASH').aggregate(Sum('total_amount'))['total_amount__sum'] or 0.0)
    upi_collected = float(invoices.filter(payment_method='UPI').aggregate(Sum('total_amount'))['total_amount__sum'] or 0.0)
    total_invoices = invoices.count()

    items_qs = InvoiceItem.objects.filter(invoice__in=invoices)
    total_units_sold = items_qs.aggregate(total_qty=Sum('quantity'))['total_qty'] or 0
    products_sold = list(
        items_qs.values('product__id', 'product__name', 'product__sku')
        .annotate(qty_sold=Sum('quantity'), gross_revenue=Sum('total_price'))
        .order_by('-qty_sold', '-gross_revenue')
    )

    return render(request, 'billing/sales_history.html', {
        'till_now_revenue': till_now_revenue,
        'cash_collected': cash_collected,
        'upi_collected': upi_collected,
        'total_gst': total_gst,
        'total_invoices': total_invoices,
        'total_units_sold': total_units_sold,
        'products_sold': products_sold,
        'invoices': invoices[:100],
    })

@login_required(login_url='/accounts/login/')
@role_required(['ADMIN', 'CASHIER'])
def process_payment(request):
    if request.method == 'POST':
        try:
            business = get_business(request)
            data = json.loads(request.body)
            
            gst_enabled = business.gst_enabled if business else True

            with transaction.atomic():
                # 1. Get or Create Customer within the business scope
                customer_name = data.get('customerName', '').strip()
                customer_phone = data.get('customerPhone', '').strip()
                customer_email = data.get('customerEmail', '').strip()
                customer_address = data.get('customerAddress', '').strip()
                customer_gstin = data.get('customerGstin', '').strip() if gst_enabled else ''
                if not customer_name:
                    customer_name = 'Walk-in Customer'
                
                customer_qs = filter_by_business(Customer.objects.all(), request).filter(name=customer_name)
                if customer_qs.exists():
                    customer = customer_qs.first()
                else:
                    customer = Customer.objects.create(business=business, name=customer_name)
                
                if customer_phone:
                    customer.phone = customer_phone
                if customer_email:
                    customer.email = customer_email
                if customer_address:
                    customer.address = customer_address
                if customer_gstin:
                    customer.gstin = customer_gstin
                customer.save()
                
                # 2. Create Invoice
                raw_gst_total = float(data.get('gstTotal', 0))
                is_igst = (bool(data.get('isIgst', False)) or is_inter_state_gst(business, customer.gstin if customer else None)) and gst_enabled
                if gst_enabled:
                    gst_total = raw_gst_total
                    grand_total = float(data['grandTotal'])
                else:
                    gst_total = 0.0
                    grand_total = max(0.0, float(data['grandTotal']) - raw_gst_total)
                if is_igst:
                    igst = gst_total
                    cgst = 0.0
                    sgst = 0.0
                else:
                    igst = 0.0
                    cgst = gst_total / 2.0
                    sgst = gst_total / 2.0
                
                applied_offer_name = data.get('appliedOfferName', '')
                discount_total = float(data.get('discountTotal', 0))

                invoice = Invoice.objects.create(
                    business=business,
                    user=request.user,
                    customer=customer,
                    total_amount=grand_total,
                    discount_amount=discount_total,
                    applied_offer_name=applied_offer_name,
                    gst_amount=gst_total,
                    cgst_amount=cgst,
                    sgst_amount=sgst,
                    igst_amount=igst,
                    is_igst=is_igst,
                    language='TA' if data.get('language') == 'TA' else 'EN',
                    payment_method=data['paymentMethod'],
                    status='PAID'
                )

                has_batch_priced_items = False

                def _allocate_purchase_fifo_cogs(inv_item_obj, prod_obj, biz_obj, qty_needed):
                    qty_to_allocate = Decimal(str(qty_needed)).quantize(Decimal('0.001'))
                    total_cogs = Decimal('0.00')
                    fifo_batches = (
                        PurchaseItem.objects.select_for_update()
                        .filter(
                            product=prod_obj,
                            purchase__business=biz_obj,
                            remaining_quantity__gt=0,
                        )
                        .select_related('purchase')
                        .order_by('purchase__purchase_date', 'id')
                    )
                    for p_item in fifo_batches:
                        if qty_to_allocate <= 0:
                            break
                        take_q = min(qty_to_allocate, Decimal(str(p_item.remaining_quantity)))
                        u_cost = Decimal(str(p_item.unit_cost))
                        alloc_cost = (u_cost * take_q).quantize(Decimal('0.01'))
                        StockFifoAllocation.objects.create(
                            invoice_item=inv_item_obj,
                            purchase_item=p_item,
                            quantity=take_q,
                            unit_cost=u_cost,
                            total_cost=alloc_cost,
                        )
                        p_item.remaining_quantity = Decimal(str(p_item.remaining_quantity)) - take_q
                        p_item.save(update_fields=['remaining_quantity'])
                        total_cogs += alloc_cost
                        qty_to_allocate -= take_q
                    if total_cogs > 0:
                        inv_item_obj.cogs_amount = total_cogs
                        inv_item_obj.save(update_fields=['cogs_amount'])

                # 3. Create Invoice Items and Update Stock
                for item in data['cart']:
                    product = get_object_or_404(filter_by_business(Product.objects.select_for_update(), request), id=item['id'])
                    item_qty = Decimal(str(item['qty'])).quantize(Decimal('0.001'))
                    if item_qty <= 0:
                        raise Exception(f"Invalid quantity for '{product.name}'.")
                    item_gst_rate = product.gst_rate if gst_enabled else 0

                    if product.item_type == 'PRODUCT' and product.batches.exists():
                        from datetime import date
                        product_batches = product.batches.select_for_update().filter(
                            Q(expiry_date__isnull=True) | Q(expiry_date__gt=date.today()),
                            stock_quantity__gt=0,
                        ).order_by(F('expiry_date').asc(nulls_last=True), 'created_at', 'id')
                        total_unexpired_stock = sum(Decimal(str(b.stock_quantity)) for b in product_batches)
                        if total_unexpired_stock < item_qty:
                            raise Exception(f"Cannot sell product '{product.name}': Insufficient unexpired batch stock. Available: {total_unexpired_stock}")

                        raw_price = Decimal(str(item['price']))
                        raw_disc = Decimal(str(item.get('discount', 0)))
                        disc_ratio = (raw_disc / raw_price) if raw_price > 0 else Decimal('0')

                        qty_left = item_qty
                        for b in product_batches:
                            if qty_left <= 0:
                                break
                            take_qty = min(qty_left, Decimal(str(b.stock_quantity)))
                            b.stock_quantity = Decimal(str(b.stock_quantity)) - take_qty
                            b.save(update_fields=['stock_quantity'])
                            qty_left -= take_qty

                            if b.selling_price is not None:
                                has_batch_priced_items = True
                                orig_unit = Decimal(str(b.selling_price)).quantize(Decimal('0.01'))
                            else:
                                orig_unit = raw_price.quantize(Decimal('0.01'))

                            disc_unit = (orig_unit * disc_ratio).quantize(Decimal('0.01'))
                            final_unit = max(Decimal('0.00'), orig_unit - disc_unit)
                            line_total = (final_unit * take_qty).quantize(Decimal('0.01'))

                            inv_item = InvoiceItem.objects.create(
                                invoice=invoice,
                                product=product,
                                quantity=take_qty,
                                unit=product.unit or 'pcs',
                                original_unit_price=orig_unit,
                                discount_amount=disc_unit,
                                unit_price=final_unit,
                                hsn_code=product.hsn_code,
                                gst_rate=item_gst_rate,
                                total_price=line_total,
                            )
                            _allocate_purchase_fifo_cogs(inv_item, product, business, take_qty)

                        next_active_batch = product.batches.filter(
                            Q(expiry_date__isnull=True) | Q(expiry_date__gt=date.today()),
                            stock_quantity__gt=0,
                        ).order_by(F('expiry_date').asc(nulls_last=True), 'created_at', 'id').first()
                        if next_active_batch and next_active_batch.selling_price is not None:
                            product.price = next_active_batch.selling_price

                        product.stock_quantity = Decimal(str(product.stock_quantity or 0)) - item_qty
                        product.save()
                    else:
                        inv_item = InvoiceItem.objects.create(
                            invoice=invoice,
                            product=product,
                            quantity=item_qty,
                            unit=product.unit or 'pcs',
                            original_unit_price=item['price'], # This is original price before discount
                            discount_amount=item.get('discount', 0),
                            unit_price=item['finalPrice'], # This is discounted price
                            hsn_code=product.hsn_code,
                            gst_rate=item_gst_rate,
                            total_price=(Decimal(str(item['finalPrice'])) * item_qty).quantize(Decimal('0.01'))
                        )

                        if product.item_type == 'PRODUCT':
                            if Decimal(str(product.stock_quantity or 0)) < item_qty:
                                raise Exception(f"Cannot sell product '{product.name}': Insufficient stock. Available: {max(Decimal('0.000'), Decimal(str(product.stock_quantity or 0)))}")
                            product.stock_quantity = Decimal(str(product.stock_quantity or 0)) - item_qty
                            product.save()
                            _allocate_purchase_fifo_cogs(inv_item, product, business, item_qty)

                if has_batch_priced_items:
                    recalc_sub = Decimal('0.00')
                    recalc_gst = Decimal('0.00')
                    recalc_disc = Decimal('0.00')
                    for ii in invoice.items.all():
                        line_tot = Decimal(str(ii.total_price))
                        recalc_sub += line_tot
                        recalc_disc += Decimal(str(ii.discount_amount)) * Decimal(str(ii.quantity))
                        if gst_enabled and Decimal(str(ii.gst_rate)) > 0:
                            recalc_gst += (line_tot * Decimal(str(ii.gst_rate)) / Decimal('100')).quantize(Decimal('0.01'))
                    invoice.gst_amount = recalc_gst
                    invoice.discount_amount = recalc_disc
                    if is_igst:
                        invoice.igst_amount = recalc_gst
                        invoice.cgst_amount = Decimal('0.00')
                        invoice.sgst_amount = Decimal('0.00')
                    else:
                        half_gst = (recalc_gst / Decimal('2')).quantize(Decimal('0.01'))
                        invoice.igst_amount = Decimal('0.00')
                        invoice.cgst_amount = half_gst
                        invoice.sgst_amount = recalc_gst - half_gst
                    invoice.total_amount = (recalc_sub + recalc_gst).quantize(Decimal('0.01'))
                    invoice.save(update_fields=['total_amount', 'discount_amount', 'gst_amount', 'cgst_amount', 'sgst_amount', 'igst_amount'])
                
            return JsonResponse({'status': 'success', 'invoice_id': invoice.id})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Invalid method'})

@login_required(login_url='/accounts/login/')
@role_required(['ADMIN', 'CASHIER'])
def view_invoice(request, pk):
    invoice = get_object_or_404(filter_by_business(Invoice.objects.all(), request), pk=pk)
    
    # Subtotal = total invoice amount - total gst
    subtotal = float(invoice.total_amount) - float(invoice.gst_amount)
    is_gst_invoice = (float(invoice.gst_amount or 0) > 0) or (invoice.business.gst_enabled if invoice.business else True)
    is_igst_invoice = is_gst_invoice and (bool(invoice.is_igst) or float(invoice.igst_amount or 0) > 0)

    items = list(invoice.items.select_related('product').all())
    total_qty = Decimal('0.000')
    total_discount = Decimal('0.00')
    for it in items:
        qty = Decimal(str(it.quantity or 0))
        total_qty += qty
        line_disc = (Decimal(str(it.discount_amount or 0)) * qty).quantize(Decimal('0.01'))
        total_discount += line_disc
        it.line_discount = line_disc
        it.base_unit_price = it.original_unit_price if Decimal(str(it.original_unit_price or 0)) > 0 else it.unit_price
        line_taxable = Decimal(str(it.total_price or 0))
        line_gst = (line_taxable * Decimal(str(it.gst_rate or 0)) / Decimal('100')).quantize(Decimal('0.01')) if is_gst_invoice else Decimal('0.00')
        it.line_gst_amount = line_gst
        it.line_final_amount = (line_taxable + line_gst).quantize(Decimal('0.01'))

    from core.sandbox_gst import has_sandbox_api_configured
    context = {
        'invoice': invoice,
        'items': items,
        'total_qty': total_qty,
        'total_discount': total_discount,
        'subtotal': round(subtotal, 2),
        'is_gst_invoice': is_gst_invoice,
        'is_igst_invoice': is_igst_invoice,
        'is_ta': invoice.language == 'TA',
        'sandbox_api_configured': has_sandbox_api_configured(invoice.business),
    }
    return render(request, 'billing/invoice.html', context)

@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
@plan_feature_required('has_festival_offers')
def manage_festival_offers(request):
    business = get_business(request)
    if request.method == 'POST':
        # Handle global toggle
        business.festival_offer_enabled = request.POST.get('festival_mode') == 'on'
        business.save()
        messages.success(request, f"Festival Offer Mode {'enabled' if business.festival_offer_enabled else 'disabled'} successfully.")
        return redirect('manage_festival_offers')

    offers = FestivalOffer.objects.filter(business=business).order_by('-priority', '-start_date')
    return render(request, 'billing/festival_offers.html', {
        'offers': offers,
        'business': business
    })

@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
@plan_feature_required('has_festival_offers')
def add_festival_offer(request):
    business = get_business(request)
    if request.method == 'POST':
        try:
            from django.utils.dateparse import parse_datetime
            name = request.POST.get('name')
            discount_type = request.POST.get('discount_type')
            discount_value = request.POST.get('discount_value')
            start_dt = parse_datetime(request.POST.get('start_date', ''))
            end_dt = parse_datetime(request.POST.get('end_date', ''))
            if start_dt and timezone.is_naive(start_dt):
                start_dt = timezone.make_aware(start_dt, timezone.get_current_timezone())
            if end_dt and timezone.is_naive(end_dt):
                end_dt = timezone.make_aware(end_dt, timezone.get_current_timezone())
            start_date = start_dt or request.POST.get('start_date')
            end_date = end_dt or request.POST.get('end_date')
            priority = request.POST.get('priority', 0)
            apply_to_all = request.POST.get('apply_to_all') == 'on'
            
            offer = FestivalOffer.objects.create(
                business=business,
                name=name,
                discount_type=discount_type,
                discount_value=discount_value,
                start_date=start_date,
                end_date=end_date,
                priority=priority,
                apply_to_all=apply_to_all
            )
            
            if not apply_to_all:
                product_ids = request.POST.getlist('products')
                category_ids = request.POST.getlist('categories')
                if product_ids:
                    offer.products.set(product_ids)
                if category_ids:
                    offer.categories.set(category_ids)
            
            messages.success(request, f"Offer '{name}' created successfully!")
            return redirect('manage_festival_offers')
        except Exception as e:
            messages.error(request, f"Error creating offer: {e}")

    products = filter_by_business(Product.objects.all(), request)
    categories = filter_by_business(Category.objects.all(), request)
    return render(request, 'billing/festival_offer_form.html', {
        'products': products,
        'categories': categories,
        'title': 'Add New Festival Offer'
    })

@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
@plan_feature_required('has_festival_offers')
def delete_festival_offer(request, pk):
    offer = get_object_or_404(FestivalOffer, pk=pk, business=get_business(request))
    name = offer.name
    offer.delete()
    messages.success(request, f"Offer '{name}' deleted successfully.")
    return redirect('manage_festival_offers')

@login_required(login_url='/accounts/login/')
@role_required(['ADMIN', 'CASHIER'])
def add_customer(request):
    if request.method == 'POST':
        try:
            business = get_business(request)
            name = request.POST.get('name', '').strip()
            phone = request.POST.get('phone', '').strip()
            email = request.POST.get('email', '').strip()
            address = request.POST.get('address', '').strip()
            gstin = request.POST.get('gstin', '').strip()
            
            if not name:
                return JsonResponse({'status': 'error', 'message': 'Name is required'})
                
            customer = Customer.objects.create(
                business=business,
                name=name,
                phone=phone,
                email=email,
                address=address,
                gstin=gstin
            )
            return JsonResponse({'status': 'success', 'id': customer.id})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Invalid method'})

@login_required(login_url='/accounts/login/')
@role_required(['ADMIN', 'CASHIER'])
def edit_customer(request, pk):
    customer = get_object_or_404(filter_by_business(Customer.objects.all(), request), pk=pk)
    if request.method == 'POST':
        try:
            customer.name = request.POST.get('name', '').strip()
            customer.phone = request.POST.get('phone', '').strip()
            customer.email = request.POST.get('email', '').strip()
            customer.address = request.POST.get('address', '').strip()
            customer.gstin = request.POST.get('gstin', '').strip()
            customer.save()
            return JsonResponse({'status': 'success'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
            
    return JsonResponse({
        'id': customer.id,
        'name': customer.name,
        'phone': customer.phone or '',
        'email': customer.email or '',
        'address': customer.address or '',
        'gstin': customer.gstin or ''
    })

@login_required(login_url='/accounts/login/')
@role_required(['ADMIN', 'CASHIER'])
def delete_customer(request, pk):
    if request.method == 'POST':
        try:
            customer = get_object_or_404(filter_by_business(Customer.objects.all(), request), pk=pk)
            customer.delete()
            return JsonResponse({'status': 'success'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Invalid method'})

@login_required(login_url='/accounts/login/')
@role_required(['ADMIN', 'CASHIER'])
def send_invoice_email(request, pk):
    if request.method == 'POST':
        try:
            invoice = get_object_or_404(filter_by_business(Invoice.objects.all(), request), pk=pk)
            recipient_email = request.POST.get('email', '').strip()
            
            if not recipient_email:
                return JsonResponse({'status': 'error', 'message': 'Recipient email address is required'})
            
            subtotal = float(invoice.total_amount) - float(invoice.gst_amount)
            
            # Context context
            context = {
                'invoice': invoice,
                'items': invoice.items.all(),
                'subtotal': round(subtotal, 2),
                'is_ta': invoice.language == 'TA',
                'domain': request.build_absolute_uri('/')[:-1] # Build root URL for logo/links
            }
            
            # Render email templates
            html_content = render_to_string('billing/email_invoice.html', context)
            text_content = strip_tags(html_content)
            
            # Dispatch email
            if invoice.language == 'TA':
                subject = f"விலைப்பட்டியல் #{invoice.id} | {invoice.business.name if invoice.business else 'RetailPos'}"
            else:
                subject = f"Tax Invoice #{invoice.id} | RetailPos"
            from_email = getattr(settings, 'DEFAULT_FROM_EMAIL', 'billing@retailpos.com')
            
            msg = EmailMultiAlternatives(subject, text_content, from_email, [recipient_email])
            msg.attach_alternative(html_content, "text/html")
            
            # Check for attached invoice image from frontend and attach
            if 'invoice_image' in request.FILES:
                invoice_img = request.FILES['invoice_image']
                msg.attach(invoice_img.name, invoice_img.read(), 'image/png')
                
            msg.send()
            
            return JsonResponse({'status': 'success'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
            
    return JsonResponse({'status': 'error', 'message': 'Invalid method'})

# ================= QUOTATIONS =================

@login_required(login_url='/accounts/login/')
@role_required(['ADMIN', 'CASHIER'])
def quotation_list(request):
    quotations = filter_by_business(Quotation.objects.select_related('customer', 'converted_invoice'), request).order_by('-date')
    return render(request, 'billing/quotations.html', {'quotations': quotations})

@login_required(login_url='/accounts/login/')
@role_required(['ADMIN', 'CASHIER'])
def create_quotation(request):
    if request.method == 'POST':
        try:
            from datetime import date, datetime, timedelta
            business = get_business(request)
            data = json.loads(request.body)
            gst_enabled = business.gst_enabled if business else True

            customer_name = data.get('customerName', '').strip() or 'Walk-in Customer'
            customer_phone = data.get('customerPhone', '').strip()
            customer_email = data.get('customerEmail', '').strip()
            customer_address = data.get('customerAddress', '').strip()
            customer_gstin = data.get('customerGstin', '').strip() if gst_enabled else ''

            customer_qs = filter_by_business(Customer.objects.all(), request).filter(name=customer_name)
            if customer_qs.exists():
                customer = customer_qs.first()
            else:
                customer = Customer.objects.create(business=business, name=customer_name)

            if customer_phone:
                customer.phone = customer_phone
            if customer_email:
                customer.email = customer_email
            if customer_address:
                customer.address = customer_address
            if customer_gstin:
                customer.gstin = customer_gstin
            customer.save()

            raw_gst_total = float(data.get('gstTotal', 0))
            is_igst = (bool(data.get('isIgst', False)) or is_inter_state_gst(business, customer.gstin if customer else None)) and gst_enabled
            if gst_enabled:
                gst_total = raw_gst_total
                grand_total = float(data['grandTotal'])
            else:
                gst_total = 0.0
                grand_total = max(0.0, float(data['grandTotal']) - raw_gst_total)

            valid_days = int(data.get('validDays', 15) or 15)
            raw_valid_until = (data.get('validUntil') or '').strip()
            valid_until_date = date.today() + timedelta(days=valid_days)
            if raw_valid_until:
                try:
                    valid_until_date = datetime.strptime(raw_valid_until, '%Y-%m-%d').date()
                except ValueError:
                    pass
            quotation = Quotation.objects.create(
                business=business,
                user=request.user,
                customer=customer,
                valid_until=valid_until_date,
                total_amount=grand_total,
                discount_amount=float(data.get('discountTotal', 0)),
                applied_offer_name=data.get('appliedOfferName', ''),
                gst_amount=gst_total,
                cgst_amount=0.0 if is_igst else gst_total / 2.0,
                sgst_amount=0.0 if is_igst else gst_total / 2.0,
                igst_amount=gst_total if is_igst else 0.0,
                is_igst=is_igst,
                language='TA' if data.get('language') == 'TA' else 'EN',
                is_gst_quotation=gst_enabled,
                notes=data.get('notes', '').strip(),
                status='ACTIVE',
            )

            for item in data['cart']:
                product = get_object_or_404(filter_by_business(Product.objects.all(), request), id=item['id'])
                QuotationItem.objects.create(
                    quotation=quotation,
                    product=product,
                    quantity=Decimal(str(item['qty'])).quantize(Decimal('0.001')),
                    original_unit_price=item['price'],
                    discount_amount=item.get('discount', 0),
                    unit_price=item['finalPrice'],
                    hsn_code=product.hsn_code,
                    gst_rate=product.gst_rate if gst_enabled else 0,
                    total_price=round(float(item['finalPrice']) * float(item['qty']), 2)
                )

            return JsonResponse({'status': 'success', 'quotation_id': quotation.id})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Invalid method'})

@login_required(login_url='/accounts/login/')
@role_required(['ADMIN', 'CASHIER'])
def view_quotation(request, pk):
    quotation = get_object_or_404(filter_by_business(Quotation.objects.all(), request), pk=pk)
    subtotal = float(quotation.total_amount) - float(quotation.gst_amount)
    return render(request, 'billing/quotation_detail.html', {
        'quotation': quotation,
        'items': quotation.items.all(),
        'subtotal': round(subtotal, 2),
        'is_gst_quotation': quotation.is_gst_quotation,
        'is_ta': quotation.language == 'TA',
    })

@login_required(login_url='/accounts/login/')
@role_required(['ADMIN', 'CASHIER'])
def convert_quotation_to_invoice(request, pk):
    quotation = get_object_or_404(filter_by_business(Quotation.objects.all(), request), pk=pk)
    if quotation.converted_invoice:
        return redirect('view_invoice', pk=quotation.converted_invoice.id)

    if request.method == 'POST':
        try:
            from datetime import date
            payment_method = request.POST.get('payment_method', 'CASH')
            if payment_method not in ['CASH', 'CARD', 'UPI']:
                payment_method = 'CASH'

            # Validate stock before creating invoice
            for q_item in quotation.items.select_related('product'):
                product = q_item.product
                if product.item_type == 'PRODUCT':
                    if product.batches.exists():
                        product_batches = product.batches.filter(
                            Q(expiry_date__isnull=True) | Q(expiry_date__gt=date.today()),
                            stock_quantity__gt=0,
                        ).order_by(F('expiry_date').asc(nulls_last=True), 'created_at', 'id')
                        total_unexpired = sum(b.stock_quantity for b in product_batches)
                        if total_unexpired < q_item.quantity:
                            messages.error(request, f"Insufficient unexpired batch stock for '{product.name}' (Available: {total_unexpired}).")
                            return redirect('view_quotation', pk=quotation.id)
                    elif product.stock_quantity < q_item.quantity:
                        messages.error(request, f"Insufficient stock for '{product.name}' (Available: {product.stock_quantity}).")
                        return redirect('view_quotation', pk=quotation.id)

            invoice = Invoice.objects.create(
                business=quotation.business,
                user=request.user,
                customer=quotation.customer,
                total_amount=quotation.total_amount,
                discount_amount=quotation.discount_amount,
                applied_offer_name=quotation.applied_offer_name,
                gst_amount=quotation.gst_amount,
                cgst_amount=quotation.cgst_amount,
                sgst_amount=quotation.sgst_amount,
                igst_amount=quotation.igst_amount,
                is_igst=quotation.is_igst,
                language=quotation.language,
                payment_method=payment_method,
                status='PAID',
            )

            for q_item in quotation.items.select_related('product'):
                product = q_item.product
                InvoiceItem.objects.create(
                    invoice=invoice,
                    product=product,
                    quantity=q_item.quantity,
                    original_unit_price=q_item.original_unit_price,
                    discount_amount=q_item.discount_amount,
                    unit_price=q_item.unit_price,
                    hsn_code=q_item.hsn_code,
                    gst_rate=q_item.gst_rate,
                    total_price=q_item.total_price,
                )
                if product.item_type == 'PRODUCT':
                    if product.batches.exists():
                        qty_left = q_item.quantity
                        for b in product.batches.filter(
                            Q(expiry_date__isnull=True) | Q(expiry_date__gt=date.today()),
                            stock_quantity__gt=0,
                        ).order_by(F('expiry_date').asc(nulls_last=True), 'created_at', 'id'):
                            if qty_left <= 0:
                                break
                            if b.stock_quantity >= qty_left:
                                b.stock_quantity -= qty_left
                                b.save()
                                qty_left = 0
                            else:
                                qty_left -= b.stock_quantity
                                b.stock_quantity = 0
                                b.save()
                    product.stock_quantity -= q_item.quantity
                    product.save()

            quotation.status = 'CONVERTED'
            quotation.converted_invoice = invoice
            quotation.save()
            messages.success(request, f"Quotation #QTN-{quotation.id} converted to Invoice #INV-{invoice.id}!")
            return redirect('view_invoice', pk=invoice.id)
        except Exception as e:
            messages.error(request, f"Error converting quotation: {str(e)}")
            return redirect('view_quotation', pk=quotation.id)
    return redirect('view_quotation', pk=quotation.id)

@login_required(login_url='/accounts/login/')
@role_required(['ADMIN', 'CASHIER'])
def update_quotation_validity(request, pk):
    quotation = get_object_or_404(filter_by_business(Quotation.objects.all(), request), pk=pk)
    if request.method == 'POST':
        from datetime import datetime
        raw_date = (request.POST.get('valid_until') or '').strip()
        if raw_date:
            try:
                quotation.valid_until = datetime.strptime(raw_date, '%Y-%m-%d').date()
                quotation.save()
                messages.success(request, f"Quotation validity updated to {quotation.valid_until.strftime('%d-%b-%Y')}.")
            except ValueError:
                messages.error(request, "Invalid date format for Valid Until.")
    return redirect('view_quotation', pk=quotation.id)

@login_required(login_url='/accounts/login/')
@role_required(['ADMIN', 'CASHIER'])
def delete_quotation(request, pk):
    quotation = get_object_or_404(filter_by_business(Quotation.objects.all(), request), pk=pk)
    if request.method == 'POST':
        quotation.delete()
        messages.success(request, "Quotation deleted successfully.")
    return redirect('quotation_list')


@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
def invoice_items_api(request, pk):
    invoice = get_object_or_404(filter_by_business(Invoice.objects.all(), request), pk=pk)
    items = [
        {
            'product_id': it.product_id or '',
            'product_name': it.display_name,
            'quantity': float(it.quantity),
            'unit_price': float(it.unit_price),
            'gst_rate': float(it.gst_rate),
        }
        for it in invoice.items.select_related('product').all()
    ]
    return JsonResponse({
        'status': 'success',
        'invoice': {
            'id': invoice.id,
            'customer_id': invoice.customer_id or '',
            'customer_name': invoice.customer.name if invoice.customer else 'Walk-in Customer',
            'is_igst': invoice.is_igst,
            'items': items,
        }
    })


@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
def add_credit_note(request):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Invalid method'})
    try:
        business = get_business(request)
        invoice_id = request.POST.get('invoice_id')
        invoice = filter_by_business(Invoice.objects.all(), request).filter(id=invoice_id).first() if invoice_id else None
        customer = invoice.customer if invoice else None
        if not customer and request.POST.get('customer_id'):
            customer = filter_by_business(Customer.objects.all(), request).filter(id=request.POST.get('customer_id')).first()

        items_payload = json.loads(request.POST.get('items_json') or '[]')
        if not items_payload:
            return JsonResponse({'status': 'error', 'message': 'Please add at least one item to the Credit Note.'})

        restore_stock = request.POST.get('restore_stock', 'true').lower() == 'true'
        reason = (request.POST.get('reason') or 'Sales Return / Discount Adjustment').strip()
        note_number = (request.POST.get('note_number') or '').strip()

        business_products = filter_by_business(Product.objects.all(), request)
        subtotal = 0.0
        total_gst = 0.0
        parsed_rows = []
        for row in items_payload:
            pid = row.get('product_id')
            qty = Decimal(str(row.get('quantity', 0) or 0)).quantize(Decimal('0.001'))
            unit_price = float(row.get('unit_price', 0.0))
            gst_rate = float(row.get('gst_rate', 0.0))
            if qty <= 0 or unit_price < 0 or gst_rate < 0:
                return JsonResponse({'status': 'error', 'message': 'Invalid quantity, price, or GST rate.'})
            product = business_products.filter(id=pid).first() if pid else None
            # unit_price on InvoiceItem is tax-exclusive; compute GST on top to match Invoice & modal preview
            line_sub = round(float(qty) * unit_price, 2)
            line_gst = round(line_sub * (gst_rate / 100.0), 2) if gst_rate > 0 else 0.0
            line_gross = round(line_sub + line_gst, 2)
            subtotal += line_sub
            total_gst += line_gst
            parsed_rows.append({
                'product': product,
                'product_name': product.name if product else (row.get('product_name') or 'Item'),
                'quantity': qty,
                'unit_price': round(unit_price, 2),
                'gst_rate': round(gst_rate, 2),
                'gst_amount': line_gst,
                'total_price': line_gross,
            })

        note_total = round(subtotal + total_gst, 2)
        if invoice:
            already_credited = sum(
                float(c.total_amount or 0)
                for c in CreditNote.objects.filter(invoice=invoice).exclude(status='CANCELLED')
            )
            remaining_inv = round(float(invoice.total_amount or 0) - already_credited, 2)
            if note_total > remaining_inv + 0.05:
                return JsonResponse({
                    'status': 'error',
                    'message': f"Credit Note total (₹{note_total:.2f}) exceeds remaining invoice value (₹{max(0.0, remaining_inv):.2f})."
                })

        force_igst = True if (invoice and invoice.is_igst) else None
        cgst, sgst, igst, is_igst = split_gst_components(
            business,
            total_gst,
            party_gstin=customer.gstin if customer else None,
            force_igst=force_igst,
        )

        with transaction.atomic():
            cn = CreditNote.objects.create(
                business=business,
                invoice=invoice,
                customer=customer,
                note_number=note_number or f"CN-{CreditNote.objects.filter(business=business).count() + 1}",
                reason=reason,
                subtotal=round(subtotal, 2),
                cgst_amount=cgst,
                sgst_amount=sgst,
                igst_amount=igst,
                gst_amount=round(total_gst, 2),
                total_amount=round(subtotal + total_gst, 2),
                is_igst=is_igst,
                restore_stock=restore_stock,
                status='DRAFT',
            )
            for item in parsed_rows:
                CreditNoteItem.objects.create(
                    credit_note=cn,
                    product=item['product'],
                    product_name=item['product_name'],
                    quantity=item['quantity'],
                    unit_price=item['unit_price'],
                    gst_rate=item['gst_rate'],
                    gst_amount=item['gst_amount'],
                    total_price=item['total_price'],
                )

        return JsonResponse({'status': 'success', 'credit_note_id': cn.id})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)})


@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
def issue_credit_note(request, note_id):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Invalid method'})
    try:
        cn = get_object_or_404(filter_by_business(CreditNote.objects.select_related('invoice'), request), id=note_id)
        if cn.status != 'DRAFT':
            return JsonResponse({'status': 'error', 'message': 'Only Draft Credit Notes can be issued.'})
        with transaction.atomic():
            if cn.restore_stock:
                for it in cn.items.select_related('product').all():
                    if it.product and it.product.item_type == 'PRODUCT':
                        p = it.product
                        restore_qty = Decimal(str(it.quantity)).quantize(Decimal('0.001'))
                        p.stock_quantity = Decimal(str(p.stock_quantity or 0)) + restore_qty
                        p.save()
                        if cn.invoice:
                            allocs = (
                                StockFifoAllocation.objects.select_for_update()
                                .filter(invoice_item__invoice=cn.invoice, invoice_item__product=p)
                                .select_related('purchase_item')
                                .order_by('-id')
                            )
                            for alloc in allocs:
                                if restore_qty <= 0:
                                    break
                                pi = alloc.purchase_item
                                headroom = max(Decimal('0.000'), Decimal(str(pi.quantity)) - Decimal(str(pi.remaining_quantity)))
                                give_back = min(restore_qty, Decimal(str(alloc.quantity)), headroom)
                                if give_back > 0:
                                    pi.remaining_quantity = Decimal(str(pi.remaining_quantity)) + give_back
                                    pi.save(update_fields=['remaining_quantity'])
                                    restore_qty -= give_back
            cn.status = 'ACTIVE'
            cn.save(update_fields=['status'])
        return JsonResponse({'status': 'success'})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)})


@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
def cancel_credit_note(request, note_id):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Invalid method'})
    try:
        cn = get_object_or_404(filter_by_business(CreditNote.objects.all(), request), id=note_id)
        if cn.status != 'ACTIVE':
            return JsonResponse({'status': 'error', 'message': 'Only Issued Credit Notes can be cancelled.'})
        with transaction.atomic():
            if cn.restore_stock:
                for it in cn.items.select_related('product').all():
                    if it.product and it.product.item_type == 'PRODUCT':
                        qty = Decimal(str(it.quantity)).quantize(Decimal('0.001'))
                        avail = Decimal(str(it.product.stock_quantity or 0))
                        if avail < qty:
                            raise ValueError(f"Cannot cancel: {qty} of '{it.product.name}' already resold (Available stock: {avail}).")
                        it.product.stock_quantity = avail - qty
                        it.product.save()
            cn.status = 'CANCELLED'
            cn.save(update_fields=['status'])
        return JsonResponse({'status': 'success'})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)})


@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
def delete_credit_note(request, note_id):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Invalid method'})
    try:
        cn = get_object_or_404(filter_by_business(CreditNote.objects.all(), request), id=note_id)
        if cn.status != 'DRAFT':
            return JsonResponse({'status': 'error', 'message': 'Only Draft Credit Notes can be deleted. Use Cancel for Issued notes.'})
        cn.delete()
        return JsonResponse({'status': 'success'})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)})


@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
def view_credit_note(request, pk):
    cn = get_object_or_404(filter_by_business(CreditNote.objects.select_related('business', 'customer', 'invoice').prefetch_related('items'), request), pk=pk)
    return render(request, 'core/gst_note_detail.html', {
        'note': cn,
        'note_kind': 'CREDIT',
        'title': f"Credit Note {cn.note_number or f'CN-{cn.id}'}",
        'party': cn.customer,
        'ref_label': f"INV-{cn.invoice.id}" if cn.invoice else '--',
        'items': cn.items.all(),
    })


_NIC_UQC_MAP = {
    'pcs': 'PCS', 'pc': 'PCS', 'nos': 'NOS',
    'kg': 'KGS', 'kgs': 'KGS',
    'g': 'GMS', 'gm': 'GMS', 'gms': 'GMS',
    'l': 'LTR', 'ltr': 'LTR',
    'ml': 'MLT', 'box': 'BOX', 'pack': 'PAC',
    'bag': 'BAG', 'bottle': 'BTL', 'dozen': 'DOZ',
    'meter': 'MTR', 'm': 'MTR', 'service': 'OTH',
}


def _build_nic_einvoice_payload(invoice):
    business = invoice.business
    customer = invoice.customer
    seller_gstin = (business.gstin or '').strip().upper() if business else ''
    buyer_gstin = (customer.gstin or '').strip().upper() if customer else ''
    if not seller_gstin:
        return None, 'Business GSTIN is required to generate E-Invoice JSON.'
    if not buyer_gstin:
        return None, 'Customer GSTIN is required (E-Invoice applies only to B2B invoices).'

    seller_state = (business.state_code or seller_gstin[:2]).strip()
    buyer_state = (customer.state_code or buyer_gstin[:2]).strip()
    inv_dt = timezone.localtime(invoice.date) if timezone.is_aware(invoice.date) else invoice.date
    doc_date = inv_dt.strftime('%d/%m/%Y')

    item_list = []
    tot_ass_val = Decimal('0.00')
    tot_cgst = Decimal('0.00')
    tot_sgst = Decimal('0.00')
    tot_igst = Decimal('0.00')
    tot_disc = Decimal('0.00')

    for idx, it in enumerate(invoice.items.all(), start=1):
        qty = Decimal(str(it.quantity or 0))
        rate = Decimal(str(it.original_unit_price or it.unit_price or 0))
        disc = (Decimal(str(it.discount_amount or 0)) * qty).quantize(Decimal('0.01'))
        ass_amt = Decimal(str(it.total_price or 0)).quantize(Decimal('0.01'))
        gst_rt = Decimal(str(it.gst_rate or 0)).quantize(Decimal('0.01'))
        tax_amt = (ass_amt * gst_rt / Decimal('100')).quantize(Decimal('0.01')) if gst_rt > 0 else Decimal('0.00')
        if invoice.is_igst:
            igst_amt, cgst_amt, sgst_amt = tax_amt, Decimal('0.00'), Decimal('0.00')
        else:
            igst_amt = Decimal('0.00')
            cgst_amt = (tax_amt / Decimal('2')).quantize(Decimal('0.01'))
            sgst_amt = tax_amt - cgst_amt

        tot_ass_val += ass_amt
        tot_disc += disc
        tot_igst += igst_amt
        tot_cgst += cgst_amt
        tot_sgst += sgst_amt

        raw_unit = (it.unit or (it.product.unit if it.product else 'pcs') or 'pcs').strip().lower()
        uqc = _NIC_UQC_MAP.get(raw_unit, 'OTH')
        is_ser = 'Y' if (it.product and it.product.item_type == 'SERVICE') else 'N'

        item_list.append({
            'SlNo': str(idx),
            'PrdDesc': (it.display_name or 'Item')[:300],
            'IsServc': is_ser,
            'HsnCd': (it.hsn_code or '9999')[:8],
            'Qty': float(qty),
            'Unit': uqc,
            'UnitPrice': float(rate),
            'TotAmt': float((rate * qty).quantize(Decimal('0.01'))),
            'Discount': float(disc),
            'AssAmt': float(ass_amt),
            'GstRt': float(gst_rt),
            'IgstAmt': float(igst_amt),
            'CgstAmt': float(cgst_amt),
            'SgstAmt': float(sgst_amt),
            'TotItemVal': float((ass_amt + tax_amt).quantize(Decimal('0.01'))),
        })

    payload = {
        'Version': '1.1',
        'TranDtls': {
            'TaxSch': 'GST',
            'SupTyp': 'B2B',
            'RegRev': 'N',
            'IgstOnIntra': 'N',
        },
        'DocDtls': {
            'Typ': 'INV',
            'No': f"INV-{invoice.id}",
            'Dt': doc_date,
        },
        'SellerDtls': {
            'Gstin': seller_gstin,
            'LglNm': (business.name or '')[:100],
            'Addr1': ((business.address or 'Address')[:100]),
            'Loc': ((business.city or 'City')[:50]),
            'Pin': int(business.pincode) if (business.pincode or '').isdigit() and len(business.pincode) == 6 else 600001,
            'Stcd': seller_state,
        },
        'BuyerDtls': {
            'Gstin': buyer_gstin,
            'LglNm': (customer.name or '')[:100],
            'Pos': buyer_state,
            'Addr1': ((customer.address or 'Address')[:100]),
            'Loc': ((customer.city or 'City')[:50]),
            'Pin': int(customer.pincode) if (customer.pincode or '').isdigit() and len(customer.pincode) == 6 else 600001,
            'Stcd': buyer_state,
        },
        'ItemList': item_list,
        'ValDtls': {
            'AssVal': float(tot_ass_val),
            'CgstVal': float(tot_cgst),
            'SgstVal': float(tot_sgst),
            'IgstVal': float(tot_igst),
            'Discount': float(tot_disc),
            'TotInvVal': float((tot_ass_val + tot_cgst + tot_sgst + tot_igst).quantize(Decimal('0.01'))),
        },
    }
    return payload, None


@login_required(login_url='/accounts/login/')
@role_required(['ADMIN', 'CASHIER'])
def download_einvoice_json(request, pk):
    from django.http import HttpResponse
    invoice = get_object_or_404(
        filter_by_business(Invoice.objects.select_related('business', 'customer').prefetch_related('items__product'), request),
        pk=pk,
    )
    payload_dict, err = _build_nic_einvoice_payload(invoice)
    if err:
        return JsonResponse({'status': 'error', 'message': err}, status=400)

    resp = HttpResponse(json.dumps([payload_dict], indent=2), content_type='application/json')
    resp['Content-Disposition'] = f'attachment; filename="einvoice_INV-{invoice.id}.json"'
    return resp


@login_required(login_url='/accounts/login/')
@role_required(['ADMIN', 'CASHIER'])
def generate_einvoice_api(request, pk):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Invalid method'})
    try:
        from core.sandbox_gst import generate_einvoice_via_sandbox
        invoice = get_object_or_404(
            filter_by_business(Invoice.objects.select_related('business', 'customer').prefetch_related('items__product'), request),
            pk=pk,
        )
        payload_dict, err = _build_nic_einvoice_payload(invoice)
        if err:
            return JsonResponse({'status': 'error', 'message': err})

        result, api_err = generate_einvoice_via_sandbox(invoice.business, payload_dict)
        if api_err:
            return JsonResponse({'status': 'error', 'message': api_err})

        invoice.irn = result['irn'][:64]
        invoice.ack_no = result['ack_no'][:30]
        invoice.ack_date = result['ack_date'][:30]
        invoice.signed_qr_code = result['signed_qr_code'] or json.dumps({
            'SellerGstin': payload_dict['SellerDtls']['Gstin'],
            'BuyerGstin': payload_dict['BuyerDtls']['Gstin'],
            'DocNo': payload_dict['DocDtls']['No'],
            'DocDt': payload_dict['DocDtls']['Dt'],
            'TotInvVal': payload_dict['ValDtls']['TotInvVal'],
            'Irn': invoice.irn,
            'AckNo': invoice.ack_no,
        })
        invoice.einvoice_status = 'GENERATED'
        invoice.einvoice_cancel_reason = ''
        invoice.einvoice_cancelled_at = None
        invoice.save(update_fields=['irn', 'ack_no', 'ack_date', 'signed_qr_code', 'einvoice_status', 'einvoice_cancel_reason', 'einvoice_cancelled_at'])
        return JsonResponse({'status': 'success', 'irn': invoice.irn})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)})


@login_required(login_url='/accounts/login/')
@role_required(['ADMIN', 'CASHIER'])
def save_einvoice_irn(request, pk):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Invalid method'})
    try:
        invoice = get_object_or_404(filter_by_business(Invoice.objects.select_related('business', 'customer'), request), pk=pk)
        irn = (request.POST.get('irn') or '').strip()
        ack_no = (request.POST.get('ack_no') or '').strip()
        ack_date = (request.POST.get('ack_date') or '').strip()
        signed_qr = (request.POST.get('signed_qr_code') or '').strip()

        if len(irn) < 16:
            return JsonResponse({'status': 'error', 'message': 'Please enter a valid IRN from the GST E-Invoice portal.'})

        if not signed_qr:
            signed_qr = json.dumps({
                'SellerGstin': (invoice.business.gstin or '') if invoice.business else '',
                'BuyerGstin': (invoice.customer.gstin or '') if invoice.customer else '',
                'DocNo': f"INV-{invoice.id}",
                'DocDt': timezone.localtime(invoice.date).strftime('%d/%m/%Y') if timezone.is_aware(invoice.date) else invoice.date.strftime('%d/%m/%Y'),
                'TotInvVal': float(invoice.total_amount),
                'Irn': irn,
                'AckNo': ack_no,
            })

        invoice.irn = irn[:64]
        invoice.ack_no = ack_no[:30]
        invoice.ack_date = ack_date[:30]
        invoice.signed_qr_code = signed_qr
        invoice.einvoice_status = 'GENERATED'
        invoice.einvoice_cancel_reason = ''
        invoice.einvoice_cancelled_at = None
        invoice.save(update_fields=['irn', 'ack_no', 'ack_date', 'signed_qr_code', 'einvoice_status', 'einvoice_cancel_reason', 'einvoice_cancelled_at'])
        return JsonResponse({'status': 'success'})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)})


@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
def cancel_einvoice(request, pk):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Invalid method'})
    try:
        invoice = get_object_or_404(filter_by_business(Invoice.objects.select_related('business'), request), pk=pk)
        reason = (request.POST.get('reason') or 'Data Entry Mistake').strip()[:100]
        if invoice.einvoice_status != 'GENERATED':
            return JsonResponse({'status': 'error', 'message': 'Only a generated E-Invoice can be cancelled.'})
        from core.sandbox_gst import has_sandbox_api_configured, cancel_einvoice_via_sandbox
        if has_sandbox_api_configured(invoice.business) and invoice.irn:
            reason_code_map = {'Duplicate': '1', 'Data Entry Mistake': '2', 'Order Cancelled': '3', 'Others': '4'}
            ok, api_err = cancel_einvoice_via_sandbox(invoice.business, invoice.irn, reason_code_map.get(reason, '2'), reason)
            if not ok:
                return JsonResponse({'status': 'error', 'message': api_err})
        invoice.einvoice_status = 'CANCELLED'
        invoice.einvoice_cancel_reason = reason
        invoice.einvoice_cancelled_at = timezone.now()
        invoice.save(update_fields=['einvoice_status', 'einvoice_cancel_reason', 'einvoice_cancelled_at'])
        return JsonResponse({'status': 'success'})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)})

