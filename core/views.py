import json
from decimal import Decimal
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from billing.models import Invoice, InvoiceItem, FestivalOffer, CreditNote, CreditNoteItem
from inventory.models import Product, Supplier, Purchase, PurchaseItem, DebitNote, DebitNoteItem
from django.db.models import Sum, F, Count
from django.db import transaction, IntegrityError
from django.db.models.functions import TruncMonth, TruncQuarter, TruncYear
from datetime import date
from django.utils import timezone
from django.contrib.auth.decorators import login_required
from core.decorators import role_required, plan_feature_required
from core.utils import filter_by_business, get_business
from core.models import Business, UserProfile, Plan, SubscriptionPayment, DeletedBusinessArchive, SubscriptionCoupon, CouponRedemption
from billing.models import FestivalOffer
from django.contrib.auth.models import User
from django.contrib import messages
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from datetime import timedelta

@login_required(login_url='/accounts/login/')
def dashboard(request):
    # Redirect Super Admins to their specific command center
    if hasattr(request.user, 'profile') and request.user.profile.role == 'SUPER_ADMIN':
        return redirect('super_admin_dashboard')
        
    try:
        local_now = timezone.localtime()
        today_start = local_now.replace(hour=0, minute=0, second=0, microsecond=0)
        tomorrow_start = today_start + timedelta(days=1)
        yesterday_start = today_start - timedelta(days=1)

        # Filter queries based on the user's shop/business (datetime range avoids MySQL CONVERT_TZ)
        todays_invoices = filter_by_business(Invoice.objects.filter(date__gte=today_start, date__lt=tomorrow_start), request)
        yesterdays_invoices = filter_by_business(Invoice.objects.filter(date__gte=yesterday_start, date__lt=today_start), request)

        today_revenue = float(todays_invoices.aggregate(Sum('total_amount'))['total_amount__sum'] or 0.00)
        today_cash_revenue = float(todays_invoices.filter(payment_method='CASH').aggregate(Sum('total_amount'))['total_amount__sum'] or 0.00)
        today_upi_revenue = float(todays_invoices.filter(payment_method='UPI').aggregate(Sum('total_amount'))['total_amount__sum'] or 0.00)
        today_card_revenue = float(todays_invoices.filter(payment_method='CARD').aggregate(Sum('total_amount'))['total_amount__sum'] or 0.00)
        total_sales = todays_invoices.count()

        yesterday_revenue = float(yesterdays_invoices.aggregate(Sum('total_amount'))['total_amount__sum'] or 0.00)
        yesterday_sales = yesterdays_invoices.count()

        if yesterday_sales > 0:
            sales_growth_pct = round(((total_sales - yesterday_sales) / yesterday_sales) * 100, 1)
        elif total_sales > 0:
            sales_growth_pct = 100.0
        else:
            sales_growth_pct = 0.0

        if yesterday_revenue > 0:
            revenue_growth_pct = round(((today_revenue - yesterday_revenue) / yesterday_revenue) * 100, 1)
        elif today_revenue > 0:
            revenue_growth_pct = 100.0
        else:
            revenue_growth_pct = 0.0

        dash_business = getattr(getattr(request.user, 'profile', None), 'business', None)
        if dash_business and not dash_business.low_stock_alerts_enabled:
            low_stock_products = 0
        else:
            low_stock_products = filter_by_business(Product.objects.filter(item_type='PRODUCT'), request).filter(stock_quantity__lte=F('min_stock_level')).count()
        
        all_invoices_qs = filter_by_business(Invoice.objects.all(), request)
        all_time_revenue = float(all_invoices_qs.aggregate(Sum('total_amount'))['total_amount__sum'] or 0.00)
        all_time_cash_revenue = float(all_invoices_qs.filter(payment_method='CASH').aggregate(Sum('total_amount'))['total_amount__sum'] or 0.00)
        all_time_upi_revenue = float(all_invoices_qs.filter(payment_method='UPI').aggregate(Sum('total_amount'))['total_amount__sum'] or 0.00)
        all_time_card_revenue = float(all_invoices_qs.filter(payment_method='CARD').aggregate(Sum('total_amount'))['total_amount__sum'] or 0.00)
        all_time_invoices_count = all_invoices_qs.count()

        from billing.models import InvoiceItem
        top_sold_products = list(
            InvoiceItem.objects.filter(invoice__in=all_invoices_qs)
            .values('product__id', 'product__name', 'product__sku')
            .annotate(qty_sold=Sum('quantity'), total_rev=Sum('total_price'))
            .order_by('-qty_sold')[:5]
        )

        # Monthly revenue breakdown (grouped in Python to avoid MySQL CONVERT_TZ dependency)
        month_totals = {}
        for inv_dt, inv_amt in all_invoices_qs.values_list('date', 'total_amount'):
            if inv_dt:
                local_dt = timezone.localtime(inv_dt) if timezone.is_aware(inv_dt) else inv_dt
                m_key = local_dt.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
                month_totals[m_key] = month_totals.get(m_key, 0.0) + float(inv_amt or 0)
        sorted_months = sorted(month_totals.keys())[:5]
        monthly_revenue_data = [month_totals[m] for m in sorted_months]
        months = [m.strftime('%b') for m in sorted_months]
        if not monthly_revenue_data:
             monthly_revenue_data = [0]
             months = ['N/A']
             
    except Exception as e:
        print("Dashboard error:", e)
        today_revenue = 0.00
        today_cash_revenue = 0.00
        today_upi_revenue = 0.00
        today_card_revenue = 0.00
        total_sales = 0
        sales_growth_pct = 0.0
        revenue_growth_pct = 0.0
        low_stock_products = 0
        all_time_revenue = 0.00
        all_time_cash_revenue = 0.00
        all_time_upi_revenue = 0.00
        all_time_card_revenue = 0.00
        all_time_invoices_count = 0
        top_sold_products = []
        monthly_revenue_data = [0]
        months = ['N/A']

    business = get_business(request)
    now = timezone.now()
    
    if business:
        active_offers = FestivalOffer.objects.filter(
            business=business,
            is_active=True,
            start_date__lte=now,
            end_date__gte=now
        ).order_by('-priority')
        festival_mode = business.festival_offer_enabled
    else:
        active_offers = FestivalOffer.objects.none()
        festival_mode = False

    days_remaining = None
    show_expiry_warning = False
    if business and business.effective_plan and business.effective_subscription_end_date:
        end_local_date = timezone.localdate(business.effective_subscription_end_date)
        days_remaining = (end_local_date - timezone.localdate()).days
        if 0 <= days_remaining <= 5:
            show_expiry_warning = True

    context = {
        'today_revenue': today_revenue,
        'today_cash_revenue': today_cash_revenue,
        'today_upi_revenue': today_upi_revenue,
        'today_card_revenue': today_card_revenue,
        'total_sales': total_sales,
        'sales_growth_pct': sales_growth_pct,
        'revenue_growth_pct': revenue_growth_pct,
        'low_stock_count': low_stock_products,
        'all_time_revenue': all_time_revenue,
        'all_time_cash_revenue': all_time_cash_revenue,
        'all_time_upi_revenue': all_time_upi_revenue,
        'all_time_card_revenue': all_time_card_revenue,
        'all_time_invoices_count': all_time_invoices_count,
        'top_sold_products': top_sold_products,
        'monthly_revenue_data': monthly_revenue_data,
        'months': months,
        'active_offers': active_offers,
        'festival_mode': festival_mode,
        'business': business,
        'show_expiry_warning': show_expiry_warning,
        'days_remaining': days_remaining
    }
    return render(request, 'core/dashboard.html', context)

@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
def reports(request):
    try:
        invoices = filter_by_business(Invoice.objects.all(), request).order_by('-date')[:50]
        purchases = filter_by_business(Purchase.objects.all(), request).order_by('-purchase_date')[:50]
        suppliers = filter_by_business(Supplier.objects.all(), request).order_by('name')
        products = filter_by_business(Product.objects.filter(item_type='PRODUCT'), request).order_by('name')
        
        all_inv_for_reports = filter_by_business(Invoice.objects.all(), request)
        cn_all = filter_by_business(CreditNote.objects.filter(status='ACTIVE'), request)
        dn_all = filter_by_business(DebitNote.objects.filter(status='ACTIVE'), request)

        cn_agg = cn_all.aggregate(
            tot=Sum('total_amount'), gst=Sum('gst_amount'), cgst=Sum('cgst_amount'), sgst=Sum('sgst_amount'), igst=Sum('igst_amount')
        )
        dn_agg = dn_all.aggregate(
            tot=Sum('total_amount'), gst=Sum('gst_amount'), cgst=Sum('cgst_amount'), sgst=Sum('sgst_amount'), igst=Sum('igst_amount')
        )

        gross_sales = float(all_inv_for_reports.aggregate(Sum('total_amount'))['total_amount__sum'] or 0.00)
        total_sales = gross_sales - float(cn_agg['tot'] or 0.00)
        cash_sales = float(all_inv_for_reports.filter(payment_method='CASH').aggregate(Sum('total_amount'))['total_amount__sum'] or 0.00)
        upi_sales = float(all_inv_for_reports.filter(payment_method='UPI').aggregate(Sum('total_amount'))['total_amount__sum'] or 0.00)
        card_sales = float(all_inv_for_reports.filter(payment_method='CARD').aggregate(Sum('total_amount'))['total_amount__sum'] or 0.00)
        gross_purchases = float(filter_by_business(Purchase.objects.all(), request).aggregate(Sum('total_amount'))['total_amount__sum'] or 0.00)
        total_purchases = gross_purchases - float(dn_agg['tot'] or 0.00)
        balance = float(total_sales) - float(total_purchases)
        
        # GST Aggregation (Net Outward Sales GST = Invoices - Credit Notes)
        total_gst = float(all_inv_for_reports.aggregate(Sum('gst_amount'))['gst_amount__sum'] or 0.00) - float(cn_agg['gst'] or 0.00)
        total_cgst = float(all_inv_for_reports.aggregate(Sum('cgst_amount'))['cgst_amount__sum'] or 0.00) - float(cn_agg['cgst'] or 0.00)
        total_sgst = float(all_inv_for_reports.aggregate(Sum('sgst_amount'))['sgst_amount__sum'] or 0.00) - float(cn_agg['sgst'] or 0.00)
        total_igst = float(all_inv_for_reports.aggregate(Sum('igst_amount'))['igst_amount__sum'] or 0.00) - float(cn_agg['igst'] or 0.00)
        taxable_value = float(total_sales) - float(total_gst)

        # Purchase GST (Net Input Tax Credit / ITC = Purchases - Debit Notes)
        purchases_qs_all = filter_by_business(Purchase.objects.all(), request)
        total_purchase_gst = float(purchases_qs_all.aggregate(Sum('gst_amount'))['gst_amount__sum'] or 0.00) - float(dn_agg['gst'] or 0.00)
        total_purchase_cgst = float(purchases_qs_all.aggregate(Sum('cgst_amount'))['cgst_amount__sum'] or 0.00) - float(dn_agg['cgst'] or 0.00)
        total_purchase_sgst = float(purchases_qs_all.aggregate(Sum('sgst_amount'))['sgst_amount__sum'] or 0.00) - float(dn_agg['sgst'] or 0.00)
        total_purchase_igst = float(purchases_qs_all.aggregate(Sum('igst_amount'))['igst_amount__sum'] or 0.00) - float(dn_agg['igst'] or 0.00)
        net_gst_payable = float(total_gst) - float(total_purchase_gst)
        
        # Dynamic GST Slabs Breakdown
        business = get_business(request)
        if request.user.is_superuser or (hasattr(request.user, 'profile') and request.user.profile.role == 'SUPER_ADMIN'):
            business_id = request.GET.get('business_id') or (request.session.get('view_business_id') if hasattr(request, 'session') else None)
            if business_id:
                items_qs = InvoiceItem.objects.filter(invoice__business_id=business_id)
                pur_items_qs = PurchaseItem.objects.filter(purchase__business_id=business_id)
            else:
                items_qs = InvoiceItem.objects.all()
                pur_items_qs = PurchaseItem.objects.all()
        else:
            items_qs = InvoiceItem.objects.filter(invoice__business=business)
            pur_items_qs = PurchaseItem.objects.filter(purchase__business=business)
            
        slab_map = {}
        for rate_val, total_val, is_igst_inv in items_qs.values_list('gst_rate', 'total_price', 'invoice__is_igst'):
            rate = float(rate_val or 0.0)
            gross = float(total_val or 0.0)
            tax = gross * (rate / (100.0 + rate)) if rate > 0 else 0.0
            taxable = gross - tax
            if rate not in slab_map:
                slab_map[rate] = {'rate': rate_val, 'taxable': 0.0, 'cgst': 0.0, 'sgst': 0.0, 'igst': 0.0, 'total_tax': 0.0, 'gross': 0.0}
            slab_map[rate]['taxable'] += taxable
            if is_igst_inv:
                slab_map[rate]['igst'] += tax
            else:
                slab_map[rate]['cgst'] += tax / 2.0
                slab_map[rate]['sgst'] += tax / 2.0
            slab_map[rate]['total_tax'] += tax
            slab_map[rate]['gross'] += gross

        gst_slabs = [
            {
                'rate': v['rate'],
                'taxable': round(v['taxable'], 2),
                'cgst': round(v['cgst'], 2),
                'sgst': round(v['sgst'], 2),
                'igst': round(v['igst'], 2),
                'total_tax': round(v['total_tax'], 2),
                'gross': round(v['gross'], 2),
            }
            for _, v in sorted(slab_map.items())
        ]

        pur_slab_map = {}
        for rate_val, pur_tax, pur_gross, is_igst_pur in pur_items_qs.values_list('gst_rate', 'gst_amount', 'total', 'purchase__is_igst'):
            rate = float(rate_val or 0.0)
            tax = float(pur_tax or 0.0)
            gross = float(pur_gross or 0.0)
            taxable = max(0.0, gross - tax)
            if rate not in pur_slab_map:
                pur_slab_map[rate] = {'rate': rate_val, 'taxable': 0.0, 'cgst': 0.0, 'sgst': 0.0, 'igst': 0.0, 'total_tax': 0.0, 'gross': 0.0}
            pur_slab_map[rate]['taxable'] += taxable
            if is_igst_pur:
                pur_slab_map[rate]['igst'] += tax
            else:
                pur_slab_map[rate]['cgst'] += tax / 2.0
                pur_slab_map[rate]['sgst'] += tax / 2.0
            pur_slab_map[rate]['total_tax'] += tax
            pur_slab_map[rate]['gross'] += gross

        purchase_gst_slabs = [
            {
                'rate': v['rate'],
                'taxable': round(v['taxable'], 2),
                'cgst': round(v['cgst'], 2),
                'sgst': round(v['sgst'], 2),
                'igst': round(v['igst'], 2),
                'total_tax': round(v['total_tax'], 2),
                'gross': round(v['gross'], 2),
            }
            for _, v in sorted(pur_slab_map.items())
        ]
            
    except Exception as e:
        print("Reports computation error:", e)
        invoices = []
        purchases = []
        suppliers = []
        products = []
        total_sales = 0.00
        total_purchases = 0.00
        balance = 0.00
        total_gst = 0.00
        total_cgst = 0.00
        total_sgst = 0.00
        total_igst = 0.00
        taxable_value = 0.00
        total_purchase_gst = 0.00
        total_purchase_cgst = 0.00
        total_purchase_sgst = 0.00
        total_purchase_igst = 0.00
        net_gst_payable = 0.00
        gst_slabs = []
        purchase_gst_slabs = []
    
    # Pass Credit Notes & Debit Notes to /reports/ Ledger
    credit_notes = filter_by_business(CreditNote.objects.select_related('invoice', 'customer').prefetch_related('items').all(), request).order_by('-date')[:50]
    debit_notes = filter_by_business(DebitNote.objects.select_related('purchase', 'supplier').prefetch_related('items').all(), request).order_by('-date')[:50]

    invoices = list(invoices)
    purchases = list(purchases)
    cn_by_inv = {}
    for cn_inv_id, cn_status, cn_tot in CreditNote.objects.filter(invoice__in=invoices).exclude(status='CANCELLED').values_list('invoice_id', 'status', 'total_amount'):
        entry = cn_by_inv.setdefault(cn_inv_id, {'issued': 0.0, 'drafts': 0, 'total': 0.0})
        amt = float(cn_tot or 0.0)
        entry['total'] += amt
        if cn_status == 'ACTIVE':
            entry['issued'] += amt
        elif cn_status == 'DRAFT':
            entry['drafts'] += 1
    for inv in invoices:
        info = cn_by_inv.get(inv.id, {'issued': 0.0, 'drafts': 0, 'total': 0.0})
        inv.cn_issued_total = round(info['issued'], 2)
        inv.cn_draft_count = info['drafts']
        inv.is_fully_credited = (float(inv.total_amount or 0.0) > 0) and (info['total'] >= float(inv.total_amount or 0.0) - 0.05)

    dn_by_pur = {}
    for dn_pur_id, dn_status, dn_tot in DebitNote.objects.filter(purchase__in=purchases).exclude(status='CANCELLED').values_list('purchase_id', 'status', 'total_amount'):
        entry = dn_by_pur.setdefault(dn_pur_id, {'issued': 0.0, 'drafts': 0, 'total': 0.0})
        amt = float(dn_tot or 0.0)
        entry['total'] += amt
        if dn_status == 'ACTIVE':
            entry['issued'] += amt
        elif dn_status == 'DRAFT':
            entry['drafts'] += 1
    for pur in purchases:
        info = dn_by_pur.get(pur.id, {'issued': 0.0, 'drafts': 0, 'total': 0.0})
        pur.dn_issued_total = round(info['issued'], 2)
        pur.dn_draft_count = info['drafts']
        pur.is_fully_debited = (float(pur.total_amount or 0.0) > 0) and (info['total'] >= float(pur.total_amount or 0.0) - 0.05)

    context = {
        'invoices': invoices,
        'purchases': purchases,
        'credit_notes': credit_notes,
        'debit_notes': debit_notes,
        'suppliers': suppliers,
        'products': products,
        'products_data': [{'id': str(p.id), 'name': p.name, 'sku': p.sku, 'gst_rate': float(p.gst_rate), 'unit': p.unit or 'pcs', 'purchase_unit': p.purchase_unit or '', 'conversion_factor': float(p.conversion_factor or 1)} for p in products],
        'total_sales': round(total_sales, 2),
        'cash_sales': round(locals().get('cash_sales', 0.0), 2),
        'upi_sales': round(locals().get('upi_sales', 0.0), 2),
        'card_sales': round(locals().get('card_sales', 0.0), 2),
        'total_purchases': round(total_purchases, 2),
        'balance': round(balance, 2),
        
        # Add GST context variables
        'gst_enabled': business.gst_enabled if business else True,
        'has_advanced_reports': bool(business.effective_plan.has_advanced_reports) if business and business.effective_plan else False,
        'initial_tab': request.GET.get('tab', 'sales'),
        'total_gst': round(total_gst, 2),
        'total_cgst': round(total_cgst, 2),
        'total_sgst': round(total_sgst, 2),
        'total_igst': round(total_igst, 2),
        'taxable_value': round(taxable_value, 2),
        'total_purchase_gst': round(total_purchase_gst, 2),
        'total_purchase_cgst': round(total_purchase_cgst, 2),
        'total_purchase_sgst': round(total_purchase_sgst, 2),
        'total_purchase_igst': round(total_purchase_igst, 2),
        'net_gst_payable': round(net_gst_payable, 2),
        'gst_slabs': gst_slabs,
        'purchase_gst_slabs': purchase_gst_slabs,
    }
    return render(request, 'core/reports.html', context)

@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
def reports_summary(request):
    try:
        invoices = filter_by_business(Invoice.objects.all(), request).values_list('date', 'total_amount')
        w_map, m_map, q_map, y_map = {}, {}, {}, {}
        for inv_dt, inv_amt in invoices:
            if not inv_dt:
                continue
            dt = timezone.localtime(inv_dt) if timezone.is_aware(inv_dt) else inv_dt
            amt = float(inv_amt or 0)

            w_key = (dt - timedelta(days=dt.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
            m_key = dt.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            q_month = ((dt.month - 1) // 3) * 3 + 1
            q_key = dt.replace(month=q_month, day=1, hour=0, minute=0, second=0, microsecond=0)
            y_key = dt.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)

            for bucket, key in ((w_map, w_key), (m_map, m_key), (q_map, q_key), (y_map, y_key)):
                if key not in bucket:
                    entry = {'period': key, 'total': 0.0, 'count': 0}
                    if bucket is w_map:
                        entry['week_end'] = key + timedelta(days=6)
                    bucket[key] = entry
                bucket[key]['total'] += amt
                bucket[key]['count'] += 1

        weekly = sorted(w_map.values(), key=lambda x: x['period'], reverse=True)
        monthly = sorted(m_map.values(), key=lambda x: x['period'], reverse=True)
        quarterly = sorted(q_map.values(), key=lambda x: x['period'], reverse=True)
        yearly = sorted(y_map.values(), key=lambda x: x['period'], reverse=True)
    except Exception as e:
        print("Analytics Error:", e)
        weekly = []
        monthly = []
        quarterly = []
        yearly = []

    context = {
        'weekly': weekly,
        'monthly': monthly,
        'quarterly': quarterly,
        'yearly': yearly
    }
    return render(request, 'core/summary.html', context)

@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
def reports_tax_profit(request):
    try:
        periods = {}
        business_invoices = filter_by_business(Invoice.objects.all(), request)
        for inv_dt, inv_amt, inv_tax in business_invoices.values_list('date', 'total_amount', 'gst_amount'):
            if not inv_dt:
                continue
            dt = timezone.localtime(inv_dt) if timezone.is_aware(inv_dt) else inv_dt
            key = dt.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            if key not in periods:
                periods[key] = {'sales': 0.0, 'tax': 0.0, 'purchases': 0.0, 'purchase_tax': 0.0, 'cogs': 0.0}
            periods[key]['sales'] += float(inv_amt or 0.0)
            periods[key]['tax'] += float(inv_tax or 0.0)

        for inv_dt, item_cogs in InvoiceItem.objects.filter(invoice__in=business_invoices).values_list('invoice__date', 'cogs_amount'):
            if not inv_dt:
                continue
            dt = timezone.localtime(inv_dt) if timezone.is_aware(inv_dt) else inv_dt
            key = dt.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            if key not in periods:
                periods[key] = {'sales': 0.0, 'tax': 0.0, 'purchases': 0.0, 'purchase_tax': 0.0, 'cogs': 0.0}
            periods[key]['cogs'] += float(item_cogs or 0.0)

        for pur_dt, pur_amt, pur_tax in filter_by_business(Purchase.objects.all(), request).values_list('purchase_date', 'total_amount', 'gst_amount'):
            if not pur_dt:
                continue
            dt = timezone.localtime(pur_dt) if timezone.is_aware(pur_dt) else pur_dt
            key = dt.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            if key not in periods:
                periods[key] = {'sales': 0.0, 'tax': 0.0, 'purchases': 0.0, 'purchase_tax': 0.0, 'cogs': 0.0}
            periods[key]['purchases'] += float(pur_amt or 0.0)
            periods[key]['purchase_tax'] += float(pur_tax or 0.0)

        for cn_dt, cn_amt, cn_tax in filter_by_business(CreditNote.objects.filter(status='ACTIVE'), request).values_list('date', 'total_amount', 'gst_amount'):
            if not cn_dt:
                continue
            dt = timezone.localtime(cn_dt) if timezone.is_aware(cn_dt) else cn_dt
            key = dt.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            if key not in periods:
                periods[key] = {'sales': 0.0, 'tax': 0.0, 'purchases': 0.0, 'purchase_tax': 0.0, 'cogs': 0.0}
            periods[key]['sales'] -= float(cn_amt or 0.0)
            periods[key]['tax'] -= float(cn_tax or 0.0)

        for dn_dt, dn_amt, dn_tax in filter_by_business(DebitNote.objects.filter(status='ACTIVE'), request).values_list('date', 'total_amount', 'gst_amount'):
            if not dn_dt:
                continue
            dt = timezone.localtime(dn_dt) if timezone.is_aware(dn_dt) else dn_dt
            key = dt.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            if key not in periods:
                periods[key] = {'sales': 0.0, 'tax': 0.0, 'purchases': 0.0, 'purchase_tax': 0.0, 'cogs': 0.0}
            periods[key]['purchases'] -= float(dn_amt or 0.0)
            periods[key]['purchase_tax'] -= float(dn_tax or 0.0)

        # Consolidate and compute financial vectors
        report_list = []
        overall_sales = 0.0
        overall_tax = 0.0
        overall_purchase_tax = 0.0
        overall_purchases = 0.0
        overall_cogs = 0.0

        for key in sorted(periods.keys(), reverse=True):
            val = periods[key]
            sales = val['sales']
            tax = val['tax']
            purchase_tax = val['purchase_tax']
            net_tax = tax - purchase_tax
            purchases = val['purchases']
            cogs = val['cogs']
            
            profit = sales - purchases
            margin = (profit / sales * 100) if sales > 0 else 0.0
            gross_profit = sales - cogs
            gross_margin = (gross_profit / sales * 100) if sales > 0 else 0.0
            
            report_list.append({
                'period': key,
                'sales': round(sales, 2),
                'tax': round(tax, 2),
                'purchase_tax': round(purchase_tax, 2),
                'net_tax': round(net_tax, 2),
                'purchases': round(purchases, 2),
                'cogs': round(cogs, 2),
                'gross_profit': round(gross_profit, 2),
                'gross_margin': round(gross_margin, 2),
                'profit': round(profit, 2),
                'margin': round(margin, 2)
            })
            
            overall_sales += sales
            overall_tax += tax
            overall_purchase_tax += purchase_tax
            overall_purchases += purchases
            overall_cogs += cogs
            
        overall_profit = overall_sales - overall_purchases
        overall_gross_profit = overall_sales - overall_cogs
        overall_net_tax = overall_tax - overall_purchase_tax
        
    except Exception as e:
        print("Tax Profit Reporter Error:", e)
        report_list = []
        overall_sales = 0.0
        overall_tax = 0.0
        overall_purchase_tax = 0.0
        overall_net_tax = 0.0
        overall_purchases = 0.0
        overall_cogs = 0.0
        overall_gross_profit = 0.0
        overall_profit = 0.0

    context = {
        'report_list': report_list,
        'overall_sales': round(overall_sales, 2),
        'overall_tax': round(overall_tax, 2),
        'overall_purchase_tax': round(overall_purchase_tax, 2),
        'overall_net_tax': round(overall_net_tax, 2),
        'overall_purchases': round(overall_purchases, 2),
        'overall_cogs': round(overall_cogs, 2),
        'overall_gross_profit': round(overall_gross_profit, 2),
        'overall_profit': round(overall_profit, 2)
    }
    return render(request, 'core/tax_profit.html', context)

def homepage(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    plans = Plan.objects.all().order_by('price_3_months')
    return render(request, 'core/home.html', {'plans': plans})

# === SUPER ADMIN VIEWS ===

@login_required(login_url='/accounts/login/')
@role_required(['SUPER_ADMIN'])
def super_admin_dashboard(request):
    businesses = Business.objects.filter(parent_business__isnull=True).exclude(name="Zenelait Infotech").annotate(
        total_invoices=Count('invoices', distinct=True),
        total_revenue=Sum('invoices__total_amount')
    )
    sub_branches = Business.objects.filter(parent_business__isnull=False).select_related(
        'parent_business', 'parent_business__subscription_plan'
    ).annotate(
        total_invoices=Count('invoices', distinct=True),
        total_revenue=Sum('invoices__total_amount')
    ).order_by('parent_business__name', 'name')

    total_businesses = businesses.count()
    total_sub_branches = sub_branches.count()
    active_subs = businesses.filter(is_subscription_active=True).count()
    live_rev = Invoice.objects.aggregate(Sum('total_amount'))['total_amount__sum'] or 0.00
    archived_rev = DeletedBusinessArchive.objects.aggregate(Sum('billing_total'))['billing_total__sum'] or 0.00
    total_rev_agg = float(live_rev) + float(archived_rev)
    plans = Plan.objects.all()
    
    # Calculate Super Admin's Subscription Earnings
    sub_rev_agg = SubscriptionPayment.objects.filter(status='SUCCESS').aggregate(Sum('amount'))['amount__sum'] or 0.00
    
    # Fetch recent payments
    recent_payments = SubscriptionPayment.objects.all().order_by('-created_at')[:10]
    
    # Calculate notifications (successful payments in the last 24 hours)
    one_day_ago = timezone.now() - timedelta(hours=24)
    recent_notifications = SubscriptionPayment.objects.filter(status='SUCCESS', updated_at__gte=one_day_ago).order_by('-updated_at')
    
    context = {
        'businesses': businesses,
        'sub_branches': sub_branches,
        'total_businesses': total_businesses,
        'total_sub_branches': total_sub_branches,
        'active_subs': active_subs,
        'total_revenue': round(total_rev_agg, 2),
        'subscription_revenue': round(sub_rev_agg, 2),
        'recent_payments': recent_payments,
        'recent_notifications': recent_notifications,
        'plans': plans,
    }
    return render(request, 'core/super_admin_dashboard.html', context)


@login_required(login_url='/accounts/login/')
@role_required(['SUPER_ADMIN'])
def toggle_subscription(request, business_id):
    business = get_object_or_404(Business, id=business_id)
    business.is_subscription_active = not business.is_subscription_active
    business.save()
    messages.success(request, f"Subscription status updated for '{business.name}'!")
    return redirect('super_admin_dashboard')

@login_required(login_url='/accounts/login/')
@role_required(['SUPER_ADMIN'])
def add_business_admin(request):
    if request.method == 'POST':
        b_name = (request.POST.get('business_name') or '').strip()
        owner_name = (request.POST.get('owner_name') or '').strip()
        phone = (request.POST.get('phone') or '').strip()
        email = (request.POST.get('email') or '').strip()
        gstin = (request.POST.get('gstin') or '').strip()
        address = (request.POST.get('address') or '').strip()
        logo = request.FILES.get('logo')
        
        username = (request.POST.get('username') or '').strip()
        password = request.POST.get('password') or ''
        
        if not b_name or not username or not password:
            messages.error(request, "Business name, username, and password are required.")
            return redirect('super_admin_dashboard')

        if User.objects.filter(username__iexact=username).exists():
            messages.error(request, f"Username '{username}' is already taken! Please choose a unique username.")
            return redirect('super_admin_dashboard')

        if Business.objects.filter(name__iexact=b_name).exists():
            messages.error(request, f"A business named '{b_name}' is already registered!")
            return redirect('super_admin_dashboard')
            
        business = Business.objects.create(
            name=b_name, owner_name=owner_name, phone=phone, email=email, gstin=gstin, address=address, logo=logo,
            subscription_plan=None,
            is_subscription_active=True,
            subscription_end_date=timezone.now() - timedelta(days=1)
        )
        
        user = User.objects.create_user(username=username, password=password, email=email)
        
        profile = user.profile
        profile.role = 'ADMIN'
        profile.business = business
        profile.save()
        
        messages.success(request, f"Successfully created business '{b_name}' and set up Admin '{username}'!")
    return redirect('super_admin_dashboard')

@login_required(login_url='/accounts/login/')
@role_required(['SUPER_ADMIN'])
def edit_business_admin(request, business_id):
    business = get_object_or_404(Business, id=business_id)
    if request.method == 'POST':
        try:
            new_name = (request.POST.get('business_name') or '').strip()
            if new_name and Business.objects.filter(name__iexact=new_name).exclude(id=business.id).exists():
                messages.error(request, f"Another business named '{new_name}' already exists!")
                return redirect('super_admin_dashboard')

            business.name = new_name or business.name
            business.owner_name = (request.POST.get('owner_name') or '').strip()
            business.phone = (request.POST.get('phone') or '').strip()
            business.email = (request.POST.get('email') or '').strip()
            business.gstin = (request.POST.get('gstin') or '').strip()
            business.address = (request.POST.get('address') or '').strip()
            
            logo = request.FILES.get('logo')
            if logo:
                business.logo = logo
                
            business.save()
            messages.success(request, f"Business details updated successfully for '{business.name}'!")
        except Exception as e:
            messages.error(request, f"Error updating business: {str(e)}")
            
    return redirect('super_admin_dashboard')
            
    return redirect('super_admin_dashboard')

@login_required(login_url='/accounts/login/')
@role_required(['SUPER_ADMIN'])
def delete_business(request, business_id):
    business = get_object_or_404(Business, id=business_id)
    name = business.name
    try:
        with transaction.atomic():
            # Archive lifetime billing stats before deleting the business's invoices
            biz_inv_qs = Invoice.objects.filter(business=business)
            inv_agg = biz_inv_qs.aggregate(cnt=Count('id'), total=Sum('total_amount'))
            inv_cnt = int(inv_agg['cnt'] or 0)
            inv_tot = inv_agg['total'] or 0.00
            if inv_cnt > 0 or float(inv_tot) > 0:
                DeletedBusinessArchive.objects.create(
                    business_name=name,
                    invoices_count=inv_cnt,
                    billing_total=inv_tot,
                )

            # Delete invoices and their items first to avoid models.PROTECT violations on InvoiceItem.product
            biz_inv_qs.delete()
            
            # Delete associated Django User objects first
            users_to_delete = User.objects.filter(profile__business=business)
            users_to_delete.delete()
            
            # Preserve business name on subscription payments before SET_NULL
            SubscriptionPayment.objects.filter(business=business, business_name_snapshot='').update(business_name_snapshot=name)

            # Cascade delete the Business object (SubscriptionPayment rows remain with business=None)
            business.delete()
        
        messages.success(request, f"Business '{name}' and all its associated staff, inventory, and invoice data have been successfully deleted.")
    except Exception as e:
        messages.error(request, f"Error deleting business '{name}': {str(e)}")
        
    return redirect('super_admin_dashboard')

# === SHOP ADMIN CASHIER MANAGEMENT ===

@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
def manage_cashiers(request):
    business = get_business(request)
    cashiers = UserProfile.objects.filter(business=business, role='CASHIER')
    return render(request, 'core/manage_cashiers.html', {
        'cashiers': cashiers,
        'business': business
    })

@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
def add_cashier(request):
    business = get_business(request)
    if business and business.effective_plan:
        max_c = business.effective_plan.max_cashiers
        if max_c != -1:
            current_c = UserProfile.objects.filter(business=business, role='CASHIER').count()
            if current_c >= max_c:
                messages.error(request, f"Cashier limit reached! Your current plan allows a maximum of {max_c} cashier accounts. Please upgrade your plan to add more.")
                return redirect('manage_cashiers')
                
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        email = request.POST.get('email')
        
        if User.objects.filter(username=username).exists():
            messages.error(request, "A user with that username already exists!")
            return render(request, 'core/add_cashier.html', {'business': business, 'error': 'Username already taken.'})
            
        user = User.objects.create_user(username=username, password=password, email=email)
        
        profile = user.profile
        profile.role = 'CASHIER'
        profile.business = business
        profile.save()
        
        messages.success(request, f"Cashier account '{username}' added successfully!")
        return redirect('manage_cashiers')
        
    return render(request, 'core/add_cashier.html', {'business': business})

@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
def edit_cashier(request, cashier_id):
    business = get_business(request)
    profile = get_object_or_404(UserProfile, id=cashier_id, business=business, role='CASHIER')
    user = profile.user
    
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password')
        
        if not username:
            return render(request, 'core/edit_cashier.html', {'business': business, 'staff': profile, 'error': 'Username is required.'})
            
        if User.objects.filter(username=username).exclude(id=user.id).exists():
            return render(request, 'core/edit_cashier.html', {'business': business, 'staff': profile, 'error': 'Username already taken.'})
            
        user.username = username
        user.email = email
        if password and password.strip():
            user.set_password(password)
        user.save()
        
        messages.success(request, f"Cashier account '{username}' updated successfully!")
        return redirect('manage_cashiers')
        
    return render(request, 'core/edit_cashier.html', {'business': business, 'staff': profile})

@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
def delete_cashier(request, cashier_id):
    business = get_business(request)
    profile = get_object_or_404(UserProfile, id=cashier_id, business=business, role='CASHIER')
    user = profile.user
    username = user.username
    user.delete()
    messages.success(request, f"Cashier account '{username}' deleted successfully.")
    return redirect('manage_cashiers')



# === PLAN MANAGEMENT (SUPER ADMIN CRUD) ===

@login_required(login_url='/accounts/login/')
@role_required(['SUPER_ADMIN'])
def super_admin_plans(request):
    plans = Plan.objects.all().order_by('price_3_months')
    coupons = SubscriptionCoupon.objects.prefetch_related('redemptions').order_by('-created_at')
    return render(request, 'core/super_admin_plans.html', {'plans': plans, 'coupons': coupons})

@login_required(login_url='/accounts/login/')
@role_required(['SUPER_ADMIN'])
def add_plan(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        price_3_months = request.POST.get('price_3_months', '0.00')
        price_6_months = request.POST.get('price_6_months', '0.00')
        price_year = request.POST.get('price_year', '0.00')
        max_cashiers = request.POST.get('max_cashiers')
        max_branches = request.POST.get('max_branches', 0) or 0
        description = request.POST.get('description')
        
        has_festival_offers = request.POST.get('has_festival_offers') == 'on'
        has_batch_tracking = request.POST.get('has_batch_tracking') == 'on'
        has_smart_insights = request.POST.get('has_smart_insights') == 'on'
        has_forecasting = request.POST.get('has_forecasting') == 'on'
        has_dynamic_pricing = request.POST.get('has_dynamic_pricing') == 'on'
        has_advanced_reports = request.POST.get('has_advanced_reports') == 'on'
        has_multi_branch = request.POST.get('has_multi_branch') == 'on'
        
        Plan.objects.create(
            name=name, price_3_months=price_3_months, price_6_months=price_6_months, price_year=price_year,
            max_cashiers=max_cashiers, max_branches=max_branches, description=description,
            has_festival_offers=has_festival_offers, has_batch_tracking=has_batch_tracking,
            has_smart_insights=has_smart_insights, has_forecasting=has_forecasting,
            has_dynamic_pricing=has_dynamic_pricing, has_advanced_reports=has_advanced_reports,
            has_multi_branch=has_multi_branch
        )
        messages.success(request, f"Plan '{name}' created successfully!")
        return redirect('super_admin_plans')
        
    return render(request, 'core/plan_form.html', {'title': 'Add Plan'})

@login_required(login_url='/accounts/login/')
@role_required(['SUPER_ADMIN'])
def edit_plan(request, plan_id):
    plan = get_object_or_404(Plan, id=plan_id)
    if request.method == 'POST':
        plan.name = request.POST.get('name')
        plan.price_3_months = request.POST.get('price_3_months', '0.00')
        plan.price_6_months = request.POST.get('price_6_months', '0.00')
        plan.price_year = request.POST.get('price_year', '0.00')
        plan.max_cashiers = request.POST.get('max_cashiers')
        plan.max_branches = request.POST.get('max_branches', 0) or 0
        plan.description = request.POST.get('description')
        
        plan.has_festival_offers = request.POST.get('has_festival_offers') == 'on'
        plan.has_batch_tracking = request.POST.get('has_batch_tracking') == 'on'
        plan.has_smart_insights = request.POST.get('has_smart_insights') == 'on'
        plan.has_forecasting = request.POST.get('has_forecasting') == 'on'
        plan.has_dynamic_pricing = request.POST.get('has_dynamic_pricing') == 'on'
        plan.has_advanced_reports = request.POST.get('has_advanced_reports') == 'on'
        plan.has_multi_branch = request.POST.get('has_multi_branch') == 'on'
        
        plan.save()
        messages.success(request, f"Plan '{plan.name}' updated successfully!")
        return redirect('super_admin_plans')
        
    return render(request, 'core/plan_form.html', {'plan': plan, 'title': 'Edit Plan'})

@login_required(login_url='/accounts/login/')
@role_required(['SUPER_ADMIN'])
def delete_plan(request, plan_id):
    plan = get_object_or_404(Plan, id=plan_id)
    if plan.businesses.exists():
        messages.error(request, f"Cannot delete plan '{plan.name}' because it has active subscriptions associated with it.")
    else:
        plan.delete()
        messages.success(request, f"Plan deleted successfully.")
    return redirect('super_admin_plans')


def _validate_coupon_for_business(code, business):
    """Validate a subscription coupon code for a given store admin business."""
    normalized = (code or '').strip().upper()
    if not normalized:
        return None, "Please enter a coupon code."
    coupon = SubscriptionCoupon.objects.filter(code=normalized).first()
    if not coupon:
        return None, f"Coupon '{normalized}' not found."
    if CouponRedemption.objects.filter(coupon=coupon, business=business).exists():
        return None, f"Coupon '{normalized}' has already been used by your store (one-time use only)."
    return coupon, None


@login_required(login_url='/accounts/login/')
@role_required(['SUPER_ADMIN'])
def add_coupon(request):
    if request.method == 'POST':
        code = (request.POST.get('code') or '').strip().upper()
        discount_type = request.POST.get('discount_type', 'PERCENTAGE')
        discount_value_raw = request.POST.get('discount_value', '0')
        availability = request.POST.get('availability', 'AVAILABLE')
        description = (request.POST.get('description') or '').strip()

        if not code:
            messages.error(request, "Coupon code is required.")
            return redirect('super_admin_plans')

        if SubscriptionCoupon.objects.filter(code=code).exists():
            messages.error(request, f"Coupon code '{code}' already exists.")
            return redirect('super_admin_plans')

        try:
            discount_value = Decimal(str(discount_value_raw))
        except Exception:
            messages.error(request, "Please enter a valid numeric discount value.")
            return redirect('super_admin_plans')

        if discount_value <= Decimal('0'):
            messages.error(request, "Discount value must be greater than 0.")
            return redirect('super_admin_plans')

        if discount_type == 'PERCENTAGE' and discount_value > Decimal('100'):
            messages.error(request, "Percentage discount cannot exceed 100%.")
            return redirect('super_admin_plans')

        if discount_type not in ('PERCENTAGE', 'FIXED'):
            discount_type = 'PERCENTAGE'
        if availability not in ('AVAILABLE', 'UNAVAILABLE'):
            availability = 'AVAILABLE'

        SubscriptionCoupon.objects.create(
            code=code,
            discount_type=discount_type,
            discount_value=discount_value,
            availability=availability,
            description=description,
        )
        messages.success(request, f"Coupon '{code}' created ({availability.lower()})!")
    return redirect('super_admin_plans')


@login_required(login_url='/accounts/login/')
@role_required(['SUPER_ADMIN'])
def toggle_coupon_availability(request, coupon_id):
    coupon = get_object_or_404(SubscriptionCoupon, id=coupon_id)
    coupon.availability = 'UNAVAILABLE' if coupon.availability == 'AVAILABLE' else 'AVAILABLE'
    coupon.save()
    messages.success(request, f"Coupon '{coupon.code}' marked as {coupon.get_availability_display()}.")
    return redirect('super_admin_plans')


@login_required(login_url='/accounts/login/')
@role_required(['SUPER_ADMIN'])
def delete_coupon(request, coupon_id):
    coupon = get_object_or_404(SubscriptionCoupon, id=coupon_id)
    code = coupon.code
    coupon.delete()
    messages.success(request, f"Coupon '{code}' deleted.")
    return redirect('super_admin_plans')


# === SUBSCRIPTIONS AND RAZORPAY ===

@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
def subscription_purchase(request):
    business = get_business(request)
    if business and business.parent_business_id:
        messages.info(request, "Sub-branches inherit their subscription from the Head Branch and cannot manage plans.")
        return redirect('dashboard')
    plans = Plan.objects.all().order_by('price_3_months')
    available_coupons = SubscriptionCoupon.objects.filter(
        availability='AVAILABLE'
    ).exclude(
        redemptions__business=business
    ).order_by('-created_at')
    return render(request, 'core/subscription_purchase.html', {
        'business': business,
        'plans': plans,
        'available_coupons': available_coupons,
    })


@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
def validate_subscription_coupon(request):
    business = get_business(request)
    if not business or business.parent_business_id:
        return JsonResponse({'valid': False, 'error': 'Only Head Branch store admins can apply coupons.'}, status=403)

    code = request.GET.get('code') or request.POST.get('code') or ''
    plan_id = request.GET.get('plan_id') or request.POST.get('plan_id')
    duration = int(request.GET.get('duration') or request.POST.get('duration') or 3)

    coupon, error = _validate_coupon_for_business(code, business)
    if error:
        return JsonResponse({'valid': False, 'error': error}, status=400)

    response_data = {
        'valid': True,
        'code': coupon.code,
        'discount_type': coupon.discount_type,
        'discount_value': str(coupon.discount_value),
        'description': coupon.description,
    }
    if plan_id:
        plan = get_object_or_404(Plan, id=plan_id)
        if duration == 6:
            orig = plan.price_6_months
        elif duration == 12:
            orig = plan.price_year
        else:
            orig = plan.price_3_months
        discount_amt, final_price = coupon.calculate_discount(orig)
        response_data.update({
            'original_price': str(orig),
            'discount_amount': str(discount_amt),
            'final_price': str(final_price),
        })
    return JsonResponse(response_data)


@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
def subscription_checkout(request, plan_id):
    business = get_business(request)
    if business and business.parent_business_id:
        messages.info(request, "Sub-branches inherit their subscription from the Head Branch and cannot manage plans.")
        return redirect('dashboard')
    plan = get_object_or_404(Plan, id=plan_id)
    
    # Get chosen duration: 3, 6, or 12 months
    duration = int(request.GET.get('duration', 3))
    if duration == 6:
        original_price = plan.price_6_months
        duration_months = 6
    elif duration == 12:
        original_price = plan.price_year
        duration_months = 12
    else:
        original_price = plan.price_3_months
        duration_months = 3

    coupon = None
    discount_amount = Decimal('0.00')
    price = original_price
    coupon_code = (request.GET.get('coupon') or '').strip().upper()
    if coupon_code:
        coupon, err = _validate_coupon_for_business(coupon_code, business)
        if err:
            messages.error(request, err)
            return redirect('subscription_purchase')
        discount_amount, price = coupon.calculate_discount(original_price)
        
    import random
    import string
    # Generate unique local order reference ID
    random_suffix = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
    order_id = f"UPI-ORD-{random_suffix}"
    
    # Get UPI ID from settings
    upi_id = getattr(settings, 'UPI_ID', 'billing@zenelait')
    
    # Construct standard UPI Payment URI
    # upi://pay?pa=merchant@upi&pn=Name&am=100&tr=Order123&cu=INR&tn=Notes
    import urllib.parse
    clean_biz_name = urllib.parse.quote(business.name)
    clean_plan_name = urllib.parse.quote(plan.name)
    upi_uri = f"upi://pay?pa={upi_id}&pn={clean_biz_name}&am={price}&tr={order_id}&cu=INR&tn=Zenelait%20-{clean_plan_name}"
    
    # Save payment history in PENDING state
    SubscriptionPayment.objects.create(
        business=business,
        plan=plan,
        razorpay_order_id=order_id, # Reusing this field as the unique order code
        amount=price,
        original_amount=original_price,
        discount_amount=discount_amount,
        coupon=coupon,
        duration_months=duration_months,
        status='PENDING'
    )
    
    from core.sandbox_gst import has_sandbox_api_configured, get_sandbox_credentials
    sandbox_creds = get_sandbox_credentials(business)
    context = {
        'business': business,
        'sandbox_api_configured': has_sandbox_api_configured(business),
        'sandbox_api_env': sandbox_creds['env'],
        'plan': plan,
        'order_id': order_id,
        'duration_months': duration_months,
        'original_price': original_price,
        'discount_amount': discount_amount,
        'coupon': coupon,
        'price': price,
        'upi_id': upi_id,
        'upi_uri': upi_uri
    }
    return render(request, 'core/subscription_checkout.html', context)

@login_required(login_url='/accounts/login/')
def payment_callback(request):
    if request.method == "POST":
        order_id = request.POST.get('order_id')
        utr_number = (request.POST.get('upi_utr_number') or '').strip()
        screenshot = request.FILES.get('payment_screenshot')
        payment = get_object_or_404(SubscriptionPayment, razorpay_order_id=order_id)

        if payment.amount > Decimal('0.00') and len(utr_number) < 6:
            messages.error(request, "Please enter a valid UPI Transaction ID / UTR number.")
            return redirect(request.META.get('HTTP_REFERER', 'subscription_purchase'))

        if payment.coupon:
            existing_redemption = CouponRedemption.objects.filter(
                coupon=payment.coupon, business=payment.business
            ).exclude(payment=payment).first()
            if existing_redemption:
                payment.status = 'FAILED'
                payment.save()
                messages.error(request, "This coupon was already used by your store.")
                return redirect('subscription_purchase')
            CouponRedemption.objects.get_or_create(
                coupon=payment.coupon,
                business=payment.business,
                defaults={'payment': payment, 'discount_amount': payment.discount_amount}
            )

        payment.upi_utr_number = utr_number or (f"COUPON-{payment.coupon.code}" if payment.coupon else "FREE-ORDER")
        if not payment.paid_at:
            payment.paid_at = timezone.now()
        if screenshot:
            payment.payment_screenshot = screenshot
        payment.save()
        
        messages.success(request, f"Your payment details (UTR: {payment.upi_utr_number}) have been successfully submitted for verification. Your subscription will be activated once the administrator confirms receipt!")
        return redirect('dashboard')
            
    return redirect('dashboard')

@login_required(login_url='/accounts/login/')
@role_required(['SUPER_ADMIN'])
def approve_upi_payment(request, payment_id):
    payment = get_object_or_404(SubscriptionPayment, id=payment_id)
    if payment.status == 'PENDING':
        now = timezone.now()
        payment.status = 'SUCCESS'
        if not payment.paid_at:
            payment.paid_at = now
        
        # Update business plan
        business = payment.business
        business.subscription_plan = payment.plan
        business.is_subscription_active = True
        
        # Extend subscription end date (stack remaining days only for paid renewals, not free demo trials)
        days_to_add = payment.duration_months * 30
        has_prior_paid_sub = SubscriptionPayment.objects.filter(business=business, status='SUCCESS').exclude(id=payment.id).exists()
        if has_prior_paid_sub and business.subscription_end_date and business.subscription_end_date > now:
            business.subscription_end_date += timedelta(days=days_to_add)
        else:
            business.subscription_end_date = now + timedelta(days=days_to_add)
        business.save()

        payment.validity_end_date = business.subscription_end_date
        payment.save()

        if payment.coupon:
            CouponRedemption.objects.get_or_create(
                coupon=payment.coupon,
                business=business,
                defaults={'payment': payment, 'discount_amount': payment.discount_amount}
            )
        
        messages.success(request, f"Approved payment for business '{business.name}'. Plan '{payment.plan.name}' activated/extended until {business.subscription_end_date.strftime('%Y-%m-%d')}!")
    else:
        messages.warning(request, "This payment has already been processed.")
    return redirect('super_admin_dashboard')

@login_required(login_url='/accounts/login/')
@role_required(['SUPER_ADMIN'])
def reject_upi_payment(request, payment_id):
    payment = get_object_or_404(SubscriptionPayment, id=payment_id)
    if payment.status == 'PENDING':
        payment.status = 'FAILED'
        payment.save()
        if payment.coupon and payment.business:
            CouponRedemption.objects.filter(coupon=payment.coupon, business=payment.business, payment=payment).delete()
        messages.error(request, f"Payment rejected for business '{payment.business.name}'.")
    else:
        messages.warning(request, "This payment has already been processed.")
    return redirect('super_admin_dashboard')

@login_required(login_url='/accounts/login/')
@role_required(['SUPER_ADMIN'])
def delete_payment(request, payment_id):
    payment = get_object_or_404(SubscriptionPayment, id=payment_id)
    ref = payment.razorpay_order_id
    payment.delete()
    messages.success(request, f"Payment record {ref} deleted successfully.")
    return redirect('super_admin_dashboard')

@login_required(login_url='/accounts/login/')
def subscription_expired(request):
    business = get_business(request)
    is_admin = hasattr(request.user, 'profile') and request.user.profile.role == 'ADMIN'
    return render(request, 'core/subscription_expired.html', {
        'business': business,
        'is_admin': is_admin
    })


def request_demo(request):
    from core.forms import DemoRequestForm
    from django.contrib.auth.hashers import make_password
    if request.method == 'POST':
        form = DemoRequestForm(request.POST)
        if form.is_valid():
            demo_req = form.save(commit=False)
            demo_req.password = make_password(form.cleaned_data['password'])
            demo_req.save()
            messages.success(request, "Your demo request has been submitted successfully! The Super Admin will review and approve it shortly.")
            return redirect('homepage')
        else:
            # Add form errors to messages so they display
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{field.replace('_', ' ').capitalize()}: {error}")
            return redirect('homepage')
    return redirect('homepage')


@login_required(login_url='/accounts/login/')
@role_required(['SUPER_ADMIN'])
def super_admin_demo_requests(request):
    from core.models import DemoRequest, PlatformSettings
    platform_settings = PlatformSettings.get_solo()
    if request.method == 'POST':
        raw_days = request.POST.get('demo_trial_days', 3)
        try:
            days = max(1, min(365, int(raw_days)))
            platform_settings.demo_trial_days = days
            platform_settings.save()
            messages.success(request, f"Default demo validity updated to {days} days for all new demo approvals.")
        except (TypeError, ValueError):
            messages.error(request, "Please enter a valid number of days (1 to 365).")
        return redirect('super_admin_demo_requests')

    pending_requests = DemoRequest.objects.filter(status='PENDING').order_by('-created_at')
    history_requests = DemoRequest.objects.exclude(status='PENDING').order_by('-updated_at')
    return render(request, 'core/super_admin_demo_requests.html', {
        'pending_requests': pending_requests,
        'history_requests': history_requests,
        'demo_trial_days': platform_settings.demo_trial_days,
    })


@login_required(login_url='/accounts/login/')
@role_required(['SUPER_ADMIN'])
def approve_demo_request(request, request_id):
    from core.models import DemoRequest, Plan, Business, PlatformSettings
    from django.contrib.auth.models import User
    demo_req = get_object_or_404(DemoRequest, id=request_id)
    if demo_req.status == 'PENDING':
        # Check if username or email was taken in the meantime
        if User.objects.filter(username__iexact=demo_req.username).exists():
            messages.error(request, "Cannot approve: Username is now taken.")
            return redirect('super_admin_demo_requests')

        trial_days = PlatformSettings.get_solo().demo_trial_days
            
        # Get Premium plan
        premium_plan = Plan.objects.filter(name__iexact='Premium').first()
        if not premium_plan:
            # Fallback to any plan
            premium_plan = Plan.objects.first()
            
        # Create Business
        business = Business.objects.create(
            name=demo_req.business_name,
            owner_name=demo_req.owner_name,
            phone=demo_req.phone,
            email=demo_req.email,
            subscription_plan=premium_plan,
            is_subscription_active=True,
            subscription_end_date=timezone.now() + timedelta(days=trial_days),
            smart_insights_enabled=True,
            forecasting_enabled=True,
            dynamic_pricing_enabled=True,
            batch_tracking_enabled=True
        )
        
        # Create User
        user = User.objects.create_user(
            username=demo_req.username,
            email=demo_req.email,
        )
        user.password = demo_req.password
        user.save()
        
        # Assign role & business
        profile = user.profile
        profile.role = 'ADMIN'
        profile.business = business
        profile.save()
        
        demo_req.status = 'APPROVED'
        demo_req.save()
        
        messages.success(request, f"Demo request approved. Business '{business.name}' created with {trial_days}-day Premium tier access!")
    else:
        messages.warning(request, "This request has already been processed.")
        
    return redirect('super_admin_demo_requests')


@login_required(login_url='/accounts/login/')
@role_required(['SUPER_ADMIN'])
def reject_demo_request(request, request_id):
    from core.models import DemoRequest
    from django.contrib.auth.models import User
    demo_req = get_object_or_404(DemoRequest, id=request_id)
    if demo_req.status in ['PENDING', 'APPROVED']:
        if demo_req.status == 'APPROVED':
            # Block the associated business
            try:
                user = User.objects.get(username=demo_req.username)
                if user.profile.business:
                    user.profile.business.is_subscription_active = False
                    user.profile.business.save()
            except User.DoesNotExist:
                pass
        demo_req.status = 'DECLINED'
        demo_req.save()
        messages.error(request, f"Demo request for '{demo_req.business_name}' declined.")
    else:
        messages.warning(request, "This request has already been processed.")
        
    return redirect('super_admin_demo_requests')


@login_required(login_url='/accounts/login/')
@role_required(['SUPER_ADMIN'])
def delete_demo_request(request, request_id):
    from core.models import DemoRequest
    from django.contrib.auth.models import User
    from billing.models import Invoice
    demo_req = get_object_or_404(DemoRequest, id=request_id)
    name = demo_req.business_name
    
    # If the request was approved, completely delete the created resources
    if demo_req.status == 'APPROVED':
        try:
            user = User.objects.get(username=demo_req.username)
            business = user.profile.business
            if business:
                # Clear invoices first to avoid integrity constraints on invoice items / products
                Invoice.objects.filter(business=business).delete()
                business.delete()
            user.delete()
        except User.DoesNotExist:
            pass
            
    demo_req.delete()
    messages.success(request, f"Demo request log and all associated login/business data for '{name}' deleted successfully.")
    return redirect('super_admin_demo_requests')


# === SECURITY SETTINGS & PASSWORD RECOVERY ===

@login_required(login_url='/accounts/login/')
def security_settings(request):
    """
    Allows any role (SUPER_ADMIN, ADMIN, CASHIER) to preconfigure
    their personal 6-digit recovery code and security question & answer.
    """
    import re
    from django.http import JsonResponse
    user = request.user
    profile = user.profile

    if request.method == 'POST':
        recovery_code = request.POST.get('recovery_code', '').strip()
        question = request.POST.get('security_question', '').strip()
        answer = request.POST.get('security_answer', '').strip()

        if recovery_code and not re.fullmatch(r'\d{6}', recovery_code):
            messages.error(request, "6-digit recovery code must contain exactly 6 numeric digits.")
            if request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.GET.get('format') == 'json':
                return JsonResponse({'status': 'error', 'message': '6-digit recovery code must contain exactly 6 numeric digits.'})
            next_url = request.POST.get('next') or request.META.get('HTTP_REFERER') or '/dashboard/'
            return redirect(next_url)

        if not recovery_code or not question or not answer:
            messages.warning(request, "Please configure your 6-digit recovery code, security question, and secret answer.")
            if request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.GET.get('format') == 'json':
                return JsonResponse({'status': 'error', 'message': 'Please configure 6-digit code, question, and answer.'})
            next_url = request.POST.get('next') or request.META.get('HTTP_REFERER') or '/dashboard/'
            return redirect(next_url)

        profile.reset_code = recovery_code
        profile.reset_code_created_at = timezone.now()
        profile.security_question = question
        profile.security_answer = answer
        profile.save(update_fields=['reset_code', 'reset_code_created_at', 'security_question', 'security_answer'])
        messages.success(request, "Recovery 6-digit code and security question saved successfully!")
        if request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.GET.get('format') == 'json':
            return JsonResponse({'status': 'success', 'message': 'Security recovery settings saved successfully.'})

        next_url = request.POST.get('next') or request.META.get('HTTP_REFERER') or '/dashboard/'
        return redirect(next_url)

    return JsonResponse({
        'username': user.username,
        'role': profile.get_role_display(),
        'has_code': bool(profile.reset_code and len(profile.reset_code.strip()) == 6),
        'security_question': profile.security_question or '',
        'has_security_question': bool(profile.security_question and profile.security_answer)
    })


def forgot_password(request):
    """
    Multi-role password recovery system with two preconfigured options:
    1) Preconfigured Six-Digit Code
    2) Preconfigured Security Question & Answer
    """
    from django.http import JsonResponse

    if request.method == 'POST':
        action = request.POST.get('action')
        username = request.POST.get('username', '').strip()

        user = User.objects.filter(username__iexact=username).first()
        if not user:
            return JsonResponse({'status': 'error', 'message': 'User with this username does not exist.'})

        profile = user.profile

        if action == 'find_user':
            return JsonResponse({
                'status': 'success',
                'username': user.username,
                'role': profile.get_role_display(),
                'has_code': bool(profile.reset_code and len(profile.reset_code.strip()) == 6),
                'has_question': bool(profile.security_question and profile.security_answer),
                'question': profile.security_question if profile.security_question else None
            })

        elif action == 'verify_code':
            code = request.POST.get('code', '').strip()
            new_password = request.POST.get('new_password', '').strip()
            confirm_password = request.POST.get('confirm_password', '').strip()

            if not profile.reset_code:
                return JsonResponse({'status': 'error', 'message': 'No 6-digit recovery code has been preconfigured for this account.'})
            if not code or len(code) != 6:
                return JsonResponse({'status': 'error', 'message': 'Please enter your 6-digit recovery code.'})
            if profile.reset_code.strip() != code:
                return JsonResponse({'status': 'error', 'message': 'Invalid 6-digit recovery code.'})
            if len(new_password) < 6:
                return JsonResponse({'status': 'error', 'message': 'Password must be at least 6 characters.'})
            if new_password != confirm_password:
                return JsonResponse({'status': 'error', 'message': 'Passwords do not match.'})

            user.set_password(new_password)
            user.save()

            return JsonResponse({'status': 'success', 'message': 'Password reset successful! You can now log in.'})

        elif action == 'verify_question':
            answer = request.POST.get('answer', '').strip()
            new_password = request.POST.get('new_password', '').strip()
            confirm_password = request.POST.get('confirm_password', '').strip()

            if not profile.security_question or not profile.security_answer:
                return JsonResponse({'status': 'error', 'message': 'No security question has been preconfigured for this account.'})
            if profile.security_answer.strip().lower() != answer.lower():
                return JsonResponse({'status': 'error', 'message': 'Incorrect security answer.'})

            if len(new_password) < 6:
                return JsonResponse({'status': 'error', 'message': 'Password must be at least 6 characters.'})
            if new_password != confirm_password:
                return JsonResponse({'status': 'error', 'message': 'Passwords do not match.'})

            user.set_password(new_password)
            user.save()

            return JsonResponse({'status': 'success', 'message': 'Password reset successful! You can now log in.'})

        return JsonResponse({'status': 'error', 'message': 'Unknown action.'})

    return render(request, 'registration/forgot_password.html')


# === MULTI-BRANCH MANAGEMENT (PREMIUM PLUS / HEAD BRANCH ADMIN) ===

@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
@plan_feature_required('has_multi_branch')
def branches_dashboard(request):
    head_business = request.user.profile.business
    if head_business.parent_business_id:
        messages.error(request, "Only the Head Branch Admin can access the Centralized Branch Dashboard.")
        return redirect('dashboard')

    sub_branches = head_business.sub_branches.all().order_by('created_at', 'id')
    all_branches = [head_business] + list(sub_branches)

    local_now = timezone.localtime()
    today_start = local_now.replace(hour=0, minute=0, second=0, microsecond=0)
    tomorrow_start = today_start + timedelta(days=1)
    week_start = today_start - timedelta(days=today_start.weekday())
    month_start = today_start.replace(day=1)
    q_month = ((today_start.month - 1) // 3) * 3 + 1
    quarter_start = today_start.replace(month=q_month, day=1)
    year_start = today_start.replace(month=1, day=1)

    branch_stats = []
    combined_today_sales = 0.0
    combined_revenue = 0.0
    combined_tax = 0.0
    combined_purchases = 0.0
    combined_invoices = 0
    combined_products = 0
    combined_low_stock = 0

    for b in all_branches:
        b_invoices = Invoice.objects.filter(business=b)
        today_sales = float(
            b_invoices.filter(date__gte=today_start, date__lt=tomorrow_start)
            .aggregate(Sum('total_amount'))['total_amount__sum'] or 0.0
        )
        rev_agg = b_invoices.aggregate(
            total_rev=Sum('total_amount'),
            total_tax=Sum('gst_amount'),
        )
        total_rev = float(rev_agg['total_rev'] or 0.0)
        total_tax = float(rev_agg['total_tax'] or 0.0)
        total_purchases = float(
            Purchase.objects.filter(business=b).aggregate(Sum('total_amount'))['total_amount__sum'] or 0.0
        )
        net_profit = total_rev - total_purchases
        profit_margin = (net_profit / total_rev * 100.0) if total_rev > 0 else 0.0

        week_agg = b_invoices.filter(date__gte=week_start).aggregate(s=Sum('total_amount'), c=Count('id'))
        month_agg = b_invoices.filter(date__gte=month_start).aggregate(s=Sum('total_amount'), c=Count('id'))
        quarter_agg = b_invoices.filter(date__gte=quarter_start).aggregate(s=Sum('total_amount'), c=Count('id'))
        year_agg = b_invoices.filter(date__gte=year_start).aggregate(s=Sum('total_amount'), c=Count('id'))

        inv_count = b_invoices.count()
        prod_count = Product.objects.filter(business=b).count()
        low_stock = Product.objects.filter(business=b, stock_quantity__lte=F('min_stock_level')).count()
        cashiers_count = UserProfile.objects.filter(business=b, role='CASHIER').count()
        admins_count = UserProfile.objects.filter(business=b, role='ADMIN').count()

        combined_today_sales += today_sales
        combined_revenue += total_rev
        combined_tax += total_tax
        combined_purchases += total_purchases
        combined_invoices += inv_count
        combined_products += prod_count
        combined_low_stock += low_stock

        branch_stats.append({
            'branch': b,
            'is_head': b.id == head_business.id,
            'today_sales': today_sales,
            'total_revenue': total_rev,
            'total_tax': round(total_tax, 2),
            'total_purchases': round(total_purchases, 2),
            'net_profit': round(net_profit, 2),
            'profit_margin': round(profit_margin, 2),
            'week_sales': round(float(week_agg['s'] or 0.0), 2),
            'week_count': week_agg['c'] or 0,
            'month_sales': round(float(month_agg['s'] or 0.0), 2),
            'month_count': month_agg['c'] or 0,
            'quarter_sales': round(float(quarter_agg['s'] or 0.0), 2),
            'quarter_count': quarter_agg['c'] or 0,
            'year_sales': round(float(year_agg['s'] or 0.0), 2),
            'year_count': year_agg['c'] or 0,
            'invoices_count': inv_count,
            'products_count': prod_count,
            'low_stock_count': low_stock,
            'cashiers_count': cashiers_count,
            'admins_count': admins_count,
        })

    combined_profit = combined_revenue - combined_purchases
    combined_margin = (combined_profit / combined_revenue * 100.0) if combined_revenue > 0 else 0.0

    # Consolidated Periodical Analytics across Head + all Sub-Branches (100% dynamic)
    w_map, m_map, q_map, y_map = {}, {}, {}, {}
    for inv_dt, inv_amt in Invoice.objects.filter(business__in=all_branches).values_list('date', 'total_amount'):
        if not inv_dt:
            continue
        dt = timezone.localtime(inv_dt) if timezone.is_aware(inv_dt) else inv_dt
        amt = float(inv_amt or 0.0)
        w_key = (dt - timedelta(days=dt.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
        m_key = dt.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        qm = ((dt.month - 1) // 3) * 3 + 1
        q_key = dt.replace(month=qm, day=1, hour=0, minute=0, second=0, microsecond=0)
        y_key = dt.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)

        for bucket, key in ((w_map, w_key), (m_map, m_key), (q_map, q_key), (y_map, y_key)):
            if key not in bucket:
                entry = {'period': key, 'total': 0.0, 'count': 0}
                if bucket is w_map:
                    entry['week_end'] = key + timedelta(days=6)
                bucket[key] = entry
            bucket[key]['total'] += amt
            bucket[key]['count'] += 1

    periodical_weekly = sorted(w_map.values(), key=lambda x: x['period'], reverse=True)[:12]
    periodical_monthly = sorted(m_map.values(), key=lambda x: x['period'], reverse=True)[:12]
    periodical_quarterly = sorted(q_map.values(), key=lambda x: x['period'], reverse=True)[:8]
    periodical_yearly = sorted(y_map.values(), key=lambda x: x['period'], reverse=True)[:5]

    plan = head_business.effective_plan
    max_branches = plan.max_branches if plan else 0
    sub_count = sub_branches.count()
    can_create_branch = (max_branches == -1) or (sub_count < max_branches)
    active_branch_id = request.session.get('active_branch_id') or head_business.id

    branch_chart_data = {
        'labels': [item['branch'].name + (' (Head)' if item['is_head'] else '') for item in branch_stats],
        'today_sales': [round(item['today_sales'], 2) for item in branch_stats],
        'total_revenue': [round(item['total_revenue'], 2) for item in branch_stats],
        'purchases': [round(item['total_purchases'], 2) for item in branch_stats],
        'net_profit': [round(item['net_profit'], 2) for item in branch_stats],
        'products': [item['products_count'] for item in branch_stats],
        'invoices': [item['invoices_count'] for item in branch_stats],
        'low_stock': [item['low_stock_count'] for item in branch_stats],
    }

    periodical_chart_data = {
        'branch_labels': branch_chart_data['labels'],
        'per_branch': {
            'weekly': [item['week_sales'] for item in branch_stats],
            'monthly': [item['month_sales'] for item in branch_stats],
            'quarterly': [item['quarter_sales'] for item in branch_stats],
            'yearly': [item['year_sales'] for item in branch_stats],
        },
        'history': {
            'weekly': {
                'labels': [r['period'].strftime('%d %b') for r in reversed(periodical_weekly)],
                'sales': [round(r['total'], 2) for r in reversed(periodical_weekly)],
            },
            'monthly': {
                'labels': [r['period'].strftime('%b %Y') for r in reversed(periodical_monthly)],
                'sales': [round(r['total'], 2) for r in reversed(periodical_monthly)],
            },
            'quarterly': {
                'labels': [f"Q{((r['period'].month - 1) // 3) + 1} {r['period'].year}" for r in reversed(periodical_quarterly)],
                'sales': [round(r['total'], 2) for r in reversed(periodical_quarterly)],
            },
            'yearly': {
                'labels': [r['period'].strftime('%Y') for r in reversed(periodical_yearly)],
                'sales': [round(r['total'], 2) for r in reversed(periodical_yearly)],
            },
        },
    }

    context = {
        'head_business': head_business,
        'branch_stats': branch_stats,
        'sub_count': sub_count,
        'max_branches': max_branches,
        'can_create_branch': can_create_branch,
        'active_branch_id': active_branch_id,
        'combined_today_sales': combined_today_sales,
        'combined_revenue': combined_revenue,
        'combined_tax': round(combined_tax, 2),
        'combined_purchases': round(combined_purchases, 2),
        'combined_profit': round(combined_profit, 2),
        'combined_margin': round(combined_margin, 2),
        'combined_invoices': combined_invoices,
        'combined_products': combined_products,
        'combined_low_stock': combined_low_stock,
        'periodical_weekly': periodical_weekly,
        'periodical_monthly': periodical_monthly,
        'periodical_quarterly': periodical_quarterly,
        'periodical_yearly': periodical_yearly,
        'branch_chart_data_json': json.dumps(branch_chart_data),
        'periodical_chart_data_json': json.dumps(periodical_chart_data),
    }
    return render(request, 'core/branches_dashboard.html', context)


@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
@plan_feature_required('has_multi_branch')
def create_sub_branch(request):
    if request.method != 'POST':
        return redirect('branches_dashboard')

    head_business = request.user.profile.business
    if head_business.parent_business_id:
        messages.error(request, "Only the Head Branch Admin can create sub-branches.")
        return redirect('dashboard')

    plan = head_business.effective_plan
    max_branches = plan.max_branches if plan else 0
    current_count = head_business.sub_branches.count()
    if max_branches != -1 and current_count >= max_branches:
        messages.error(request, f"Sub-branch limit reached ({max_branches} max on {plan.name}).")
        return redirect('branches_dashboard')

    name = request.POST.get('name', '').strip()
    phone = request.POST.get('phone', '').strip()
    email = request.POST.get('email', '').strip()
    gstin = request.POST.get('gstin', '').strip()
    logo = request.FILES.get('logo')
    addr1 = request.POST.get('address_line_1', '').strip()
    addr2 = request.POST.get('address_line_2', '').strip()
    city = request.POST.get('city', '').strip()
    state = request.POST.get('state', '').strip()
    pincode = request.POST.get('pincode', '').strip()

    admin_username = request.POST.get('admin_username', '').strip()
    admin_password = request.POST.get('admin_password', '').strip()

    if not name:
        messages.error(request, "Sub-branch name is required.")
        return redirect('branches_dashboard')

    if admin_username and User.objects.filter(username__iexact=admin_username).exists():
        messages.error(request, f"Username '{admin_username}' is already taken. Please choose another.")
        return redirect('branches_dashboard')

    if admin_username and len(admin_password) < 6:
        messages.error(request, "Branch admin password must be at least 6 characters.")
        return redirect('branches_dashboard')

    line1 = ", ".join(part for part in [addr1, addr2] if part)
    city_state = ", ".join(part for part in [city, state] if part)
    line2 = f"{city_state} - {pincode}".strip(" -") if pincode else city_state
    full_address = "\n".join(part for part in [line1, line2] if part)

    try:
        with transaction.atomic():
            sub_branch = Business.objects.create(
                name=name,
                parent_business=head_business,
                owner_name=head_business.owner_name,
                phone=phone or None,
                email=email or None,
                gstin=gstin or None,
                address=full_address or None,
                logo=logo,
                is_subscription_active=True,
            )
            if admin_username and admin_password:
                branch_user = User.objects.create_user(username=admin_username, password=admin_password, email=email or '')
                UserProfile.objects.update_or_create(
                    user=branch_user,
                    defaults={'business': sub_branch, 'role': 'ADMIN'},
                )
    except IntegrityError:
        messages.error(request, "Could not create sub-branch. Please check the branch admin username and try again.")
        return redirect('branches_dashboard')

    messages.success(request, f"Sub-branch '{sub_branch.name}' created with isolated data (starting fresh at 0).")
    return redirect('branches_dashboard')


@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
@plan_feature_required('has_multi_branch')
def switch_branch(request, branch_id):
    head_business = request.user.profile.business
    if head_business.parent_business_id:
        messages.error(request, "Sub-branch admins cannot switch branches.")
        return redirect('dashboard')

    if branch_id == head_business.id:
        request.session.pop('active_branch_id', None)
        messages.info(request, f"Switched back to Head Branch: {head_business.name}")
    else:
        branch = get_object_or_404(Business, id=branch_id, parent_business=head_business)
        request.session['active_branch_id'] = branch.id
        messages.success(request, f"Now managing Sub-Branch: {branch.name}")

    next_url = request.GET.get('next')
    if next_url == 'branches':
        return redirect('branches_dashboard')
    return redirect('dashboard')


@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
@plan_feature_required('has_multi_branch')
def delete_sub_branch(request, branch_id):
    if request.method != 'POST':
        return redirect('branches_dashboard')

    head_business = request.user.profile.business
    if head_business.parent_business_id:
        messages.error(request, "Only the Head Branch Admin can delete sub-branches.")
        return redirect('dashboard')

    branch = get_object_or_404(Business, id=branch_id, parent_business=head_business)
    branch_name = branch.name

    if request.session.get('active_branch_id') == branch.id:
        request.session.pop('active_branch_id', None)

    with transaction.atomic():
        branch_user_ids = list(branch.users.values_list('user_id', flat=True))
        branch.delete()
        User.objects.filter(id__in=branch_user_ids, is_superuser=False).exclude(id=request.user.id).delete()

    messages.success(request, f"Sub-branch '{branch_name}' and its branch-specific data have been deleted.")
    return redirect('branches_dashboard')


# === GSTR-1, GSTR-2B RECONCILIATION & GSTR-3B RETURNS ===

def _parse_gstr2b_json_dict(data):
    """Extract normalized GSTR-2B B2B invoice dicts from GST Portal / Sandbox JSON."""
    entries = []
    b2b_list = []
    if isinstance(data, dict):
        b2b_list = (
            data.get('data', {}).get('docdata', {}).get('b2b')
            or data.get('docdata', {}).get('b2b')
            or data.get('b2b')
            or []
        )
    for sup in b2b_list:
        ctin = (sup.get('ctin') or '').strip().upper()
        trdnm = (sup.get('trdnm') or '').strip()
        for inv in sup.get('inv', []):
            igst = float(inv.get('igst') or 0.0)
            cgst = float(inv.get('cgst') or 0.0)
            sgst = float(inv.get('sgst') or 0.0)
            txval = float(inv.get('txval') or 0.0)
            val = float(inv.get('val') or (txval + igst + cgst + sgst))
            entries.append({
                'gstin': ctin,
                'supplier_name': trdnm or ctin or 'Unknown',
                'invoice_no': str(inv.get('inum') or '').strip(),
                'date': str(inv.get('dt') or '').strip(),
                'taxable': round(txval, 2),
                'igst': round(igst, 2),
                'cgst': round(cgst, 2),
                'sgst': round(sgst, 2),
                'total_gst': round(igst + cgst + sgst, 2),
                'total': round(val, 2),
            })
    return entries


def _parse_gstr2b_upload(uploaded_file):
    """Parse uploaded GSTR-2B JSON (GST portal format) or CSV into normalized invoice dicts."""
    import csv
    import io
    raw_bytes = uploaded_file.read()
    text = raw_bytes.decode('utf-8-sig', errors='ignore').strip()
    filename = (uploaded_file.name or '').lower()
    entries = []

    if filename.endswith('.json') or text.startswith('{') or text.startswith('['):
        data = json.loads(text)
        return _parse_gstr2b_json_dict(data)
    else:
        reader = csv.DictReader(io.StringIO(text))
        for row in reader:
            norm = {k.strip().lower(): (v or '').strip() for k, v in row.items() if k}
            gstin = (norm.get('gstin') or norm.get('supplier gstin') or norm.get('ctin') or '').upper()
            inv_no = norm.get('invoice number') or norm.get('invoice no') or norm.get('inum') or norm.get('bill no') or ''
            if not inv_no and not gstin:
                continue
            igst = float(norm.get('igst') or 0.0)
            cgst = float(norm.get('cgst') or 0.0)
            sgst = float(norm.get('sgst') or 0.0)
            txval = float(norm.get('taxable value') or norm.get('taxable') or 0.0)
            total = float(norm.get('invoice value') or norm.get('total') or (txval + igst + cgst + sgst))
            entries.append({
                'gstin': gstin,
                'supplier_name': norm.get('supplier name') or norm.get('trade name') or gstin or 'Unknown',
                'invoice_no': inv_no,
                'date': norm.get('invoice date') or norm.get('date') or '',
                'taxable': round(txval, 2),
                'igst': round(igst, 2),
                'cgst': round(cgst, 2),
                'sgst': round(sgst, 2),
                'total_gst': round(igst + cgst + sgst, 2),
                'total': round(total, 2),
            })
    return entries


@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
@plan_feature_required('has_advanced_reports')
def gst_returns(request):
    from django.http import HttpResponse
    business = get_business(request)
    local_now = timezone.localtime()
    selected_month = (request.GET.get('month') or request.POST.get('month') or local_now.strftime('%Y-%m')).strip()

    inv_qs = filter_by_business(Invoice.objects.select_related('customer').prefetch_related('items__product').all(), request)
    cn_qs = filter_by_business(CreditNote.objects.select_related('customer', 'invoice').all(), request)
    pur_qs = filter_by_business(Purchase.objects.select_related('supplier').all(), request)
    dn_qs = filter_by_business(DebitNote.objects.select_related('supplier', 'purchase').all(), request)

    if selected_month != 'all':
        try:
            from datetime import datetime
            year_num, month_num = map(int, selected_month.split('-'))
            tz = timezone.get_current_timezone()
            month_start = timezone.make_aware(datetime(year_num, month_num, 1, 0, 0, 0), tz)
            if month_num == 12:
                next_month_start = timezone.make_aware(datetime(year_num + 1, 1, 1, 0, 0, 0), tz)
            else:
                next_month_start = timezone.make_aware(datetime(year_num, month_num + 1, 1, 0, 0, 0), tz)
            inv_qs = inv_qs.filter(date__gte=month_start, date__lt=next_month_start)
            cn_qs = cn_qs.filter(date__gte=month_start, date__lt=next_month_start)
            pur_qs = pur_qs.filter(purchase_date__gte=month_start, purchase_date__lt=next_month_start)
            dn_qs = dn_qs.filter(date__gte=month_start, date__lt=next_month_start)
        except Exception:
            selected_month = 'all'

    invoices = list(inv_qs.order_by('-date'))
    credit_notes = list(cn_qs.order_by('-date'))
    purchases = list(pur_qs.order_by('-purchase_date'))
    debit_notes = list(dn_qs.order_by('-date'))

    # --- GSTR-1 ---
    b2b_invoices = [inv for inv in invoices if inv.customer and (inv.customer.gstin or '').strip()]
    b2c_invoices = [inv for inv in invoices if not (inv.customer and (inv.customer.gstin or '').strip())]

    hsn_map = {}
    for inv in invoices:
        for it in inv.items.all():
            hsn = (it.hsn_code or '--').strip() or '--'
            rate = float(it.gst_rate or 0.0)
            key = (hsn, rate)
            gross = float(it.total_price or 0.0)
            tax = round(gross * (rate / (100.0 + rate)), 2) if rate > 0 else 0.0
            taxable = round(gross - tax, 2)
            if key not in hsn_map:
                hsn_map[key] = {'hsn': hsn, 'rate': rate, 'qty': 0.0, 'taxable': 0.0, 'igst': 0.0, 'cgst': 0.0, 'sgst': 0.0, 'total': 0.0}
            hsn_map[key]['qty'] = round(hsn_map[key]['qty'] + float(it.quantity or 0), 3)
            hsn_map[key]['taxable'] += taxable
            if inv.is_igst:
                hsn_map[key]['igst'] += tax
            else:
                hsn_map[key]['cgst'] += round(tax / 2.0, 2)
                hsn_map[key]['sgst'] += round(tax - round(tax / 2.0, 2), 2)
            hsn_map[key]['total'] += gross

    hsn_summary = [
        {
            'hsn': v['hsn'],
            'rate': v['rate'],
            'qty': v['qty'],
            'taxable': round(v['taxable'], 2),
            'igst': round(v['igst'], 2),
            'cgst': round(v['cgst'], 2),
            'sgst': round(v['sgst'], 2),
            'total': round(v['total'], 2),
        }
        for v in hsn_map.values()
    ]

    # Table 13: Document Summary (Documents Issued)
    doc_summary = []
    if invoices:
        inv_sorted = sorted(invoices, key=lambda x: x.id)
        inv_cancelled = sum(1 for i in inv_sorted if i.status == 'CANCELLED')
        doc_summary.append({
            'doc_num': 1,
            'nature': 'Invoices for outward supply',
            'from_no': f"INV-{inv_sorted[0].id}",
            'to_no': f"INV-{inv_sorted[-1].id}",
            'total_count': len(inv_sorted),
            'cancelled': inv_cancelled,
            'net_issued': len(inv_sorted) - inv_cancelled,
        })
    gst_credit_notes = [c for c in credit_notes if c.status != 'DRAFT']
    gst_debit_notes = [d for d in debit_notes if d.status != 'DRAFT']
    if gst_credit_notes:
        cn_sorted = sorted(gst_credit_notes, key=lambda x: x.id)
        cn_cancelled = sum(1 for c in cn_sorted if c.status == 'CANCELLED')
        doc_summary.append({
            'doc_num': 5,
            'nature': 'Credit Note',
            'from_no': cn_sorted[0].note_number or f"CN-{cn_sorted[0].id}",
            'to_no': cn_sorted[-1].note_number or f"CN-{cn_sorted[-1].id}",
            'total_count': len(cn_sorted),
            'cancelled': cn_cancelled,
            'net_issued': len(cn_sorted) - cn_cancelled,
        })
    if gst_debit_notes:
        dn_sorted = sorted(gst_debit_notes, key=lambda x: x.id)
        dn_cancelled = sum(1 for d in dn_sorted if d.status == 'CANCELLED')
        doc_summary.append({
            'doc_num': 4,
            'nature': 'Debit Note',
            'from_no': dn_sorted[0].note_number or f"DN-{dn_sorted[0].id}",
            'to_no': dn_sorted[-1].note_number or f"DN-{dn_sorted[-1].id}",
            'total_count': len(dn_sorted),
            'cancelled': dn_cancelled,
            'net_issued': len(dn_sorted) - dn_cancelled,
        })
    active_credit_notes = [c for c in credit_notes if c.status == 'ACTIVE']
    active_debit_notes = [d for d in debit_notes if d.status == 'ACTIVE']

    # Export GSTR-1 JSON if requested
    if request.GET.get('export') == 'gstr1_json':
        b2b_export = {}
        for inv in b2b_invoices:
            ctin = inv.customer.gstin.strip().upper()
            b2b_export.setdefault(ctin, []).append({
                'inum': f"INV-{inv.id}",
                'idt': timezone.localtime(inv.date).strftime('%d-%m-%Y'),
                'val': float(inv.total_amount),
                'txval': round(float(inv.total_amount) - float(inv.gst_amount), 2),
                'iamt': float(inv.igst_amount),
                'camt': float(inv.cgst_amount),
                'samt': float(inv.sgst_amount),
            })
        payload = {
            'gstin': (business.gstin or '') if business else '',
            'fp': selected_month,
            'b2b': [{'ctin': k, 'inv': v} for k, v in b2b_export.items()],
            'b2cs': [
                {
                    'inv': f"INV-{inv.id}",
                    'dt': timezone.localtime(inv.date).strftime('%d-%m-%Y'),
                    'txval': round(float(inv.total_amount) - float(inv.gst_amount), 2),
                    'iamt': float(inv.igst_amount),
                    'camt': float(inv.cgst_amount),
                    'samt': float(inv.sgst_amount),
                }
                for inv in b2c_invoices
            ],
            'cdnr': [
                {
                    'nt_num': cn.note_number or f"CN-{cn.id}",
                    'nt_dt': timezone.localtime(cn.date).strftime('%d-%m-%Y'),
                    'val': float(cn.total_amount),
                    'txval': float(cn.subtotal),
                    'iamt': float(cn.igst_amount),
                    'camt': float(cn.cgst_amount),
                    'samt': float(cn.sgst_amount),
                }
                for cn in active_credit_notes
            ],
            'hsn': {'data': hsn_summary},
            'doc_issue': {
                'doc_det': [
                    {
                        'doc_num': d['doc_num'],
                        'doc_typ': d['nature'],
                        'docs': [{
                            'num': 1,
                            'from': d['from_no'],
                            'to': d['to_no'],
                            'totnum': d['total_count'],
                            'cancel': d['cancelled'],
                            'net_issue': d['net_issued'],
                        }],
                    }
                    for d in doc_summary
                ]
            },
        }
        resp = HttpResponse(json.dumps(payload, indent=2), content_type='application/json')
        resp['Content-Disposition'] = f'attachment; filename="GSTR1_{selected_month}.json"'
        return resp

    # --- GSTR-3B Summary (Sales - Credit Notes vs Purchases - Debit Notes) ---
    sales_gross = sum(float(i.total_amount or 0) for i in invoices)
    sales_igst = sum(float(i.igst_amount or 0) for i in invoices)
    sales_cgst = sum(float(i.cgst_amount or 0) for i in invoices)
    sales_sgst = sum(float(i.sgst_amount or 0) for i in invoices)
    sales_taxable = sales_gross - (sales_igst + sales_cgst + sales_sgst)

    cn_taxable = sum(float(c.subtotal or 0) for c in active_credit_notes)
    cn_igst = sum(float(c.igst_amount or 0) for c in active_credit_notes)
    cn_cgst = sum(float(c.cgst_amount or 0) for c in active_credit_notes)
    cn_sgst = sum(float(c.sgst_amount or 0) for c in active_credit_notes)

    outward_taxable = round(sales_taxable - cn_taxable, 2)
    outward_igst = round(sales_igst - cn_igst, 2)
    outward_cgst = round(sales_cgst - cn_cgst, 2)
    outward_sgst = round(sales_sgst - cn_sgst, 2)

    pur_gross = sum(float(p.total_amount or 0) for p in purchases)
    pur_igst = sum(float(p.igst_amount or 0) for p in purchases)
    pur_cgst = sum(float(p.cgst_amount or 0) for p in purchases)
    pur_sgst = sum(float(p.sgst_amount or 0) for p in purchases)
    pur_taxable = pur_gross - (pur_igst + pur_cgst + pur_sgst)

    dn_taxable = sum(float(d.subtotal or 0) for d in active_debit_notes)
    dn_igst = sum(float(d.igst_amount or 0) for d in active_debit_notes)
    dn_cgst = sum(float(d.cgst_amount or 0) for d in active_debit_notes)
    dn_sgst = sum(float(d.sgst_amount or 0) for d in active_debit_notes)

    itc_taxable = round(pur_taxable - dn_taxable, 2)
    itc_igst = round(pur_igst - dn_igst, 2)
    itc_cgst = round(pur_cgst - dn_cgst, 2)
    itc_sgst = round(pur_sgst - dn_sgst, 2)

    net_igst = round(outward_igst - itc_igst, 2)
    net_cgst = round(outward_cgst - itc_cgst, 2)
    net_sgst = round(outward_sgst - itc_sgst, 2)
    net_total_payable = round(net_igst + net_cgst + net_sgst, 2)

    # --- GSTR-2B Reconciliation & CSV Export ---
    if request.GET.get('export') == 'gstr2b_csv':
        import csv
        import io
        rows_to_export = request.session.get('last_gstr2b_rows', [])
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(['GSTIN', 'Supplier Name', 'Invoice Number', 'Invoice Date', 'Taxable Value', 'IGST', 'CGST', 'SGST', 'Invoice Value'])
        for r in rows_to_export:
            writer.writerow([r.get('gstin', ''), r.get('supplier_name', ''), r.get('invoice_no', ''), r.get('date', ''), r.get('taxable', 0), r.get('igst', 0), r.get('cgst', 0), r.get('sgst', 0), r.get('total', 0)])
        resp = HttpResponse(buf.getvalue(), content_type='text/csv')
        resp['Content-Disposition'] = f'attachment; filename="GSTR2B_{selected_month}.csv"'
        return resp

    recon_results = None
    active_tab = request.GET.get('tab') or request.POST.get('active_tab') or 'gstr1'
    portal_rows = None
    if request.method == 'POST' and request.POST.get('action') == 'fetch_gstr2b_api':
        active_tab = 'gstr2b'
        if selected_month == 'all' or '-' not in selected_month:
            messages.error(request, 'Please select a specific month (YYYY-MM) to fetch GSTR-2B from Sandbox API.')
        else:
            from core.sandbox_gst import fetch_gstr2b_via_sandbox
            yr, mo = selected_month.split('-', 1)
            api_json, api_err = fetch_gstr2b_via_sandbox(business, yr, mo)
            if api_err:
                messages.error(request, f"Sandbox GSTR-2B API error: {api_err}")
            else:
                portal_rows = _parse_gstr2b_json_dict(api_json)
                request.session['last_gstr2b_rows'] = portal_rows
                messages.success(request, f"Fetched {len(portal_rows)} GSTR-2B records from Sandbox API.")
    elif request.method == 'POST' and request.FILES.get('gstr2b_file'):
        active_tab = 'gstr2b'
        try:
            portal_rows = _parse_gstr2b_upload(request.FILES['gstr2b_file'])
            request.session['last_gstr2b_rows'] = portal_rows
        except Exception as e:
            messages.error(request, f"Could not parse GSTR-2B file: {str(e)}")

    if portal_rows is not None:
        try:
            books_map = {}
            for p in purchases:
                sup_gstin = (p.supplier.gstin or '').strip().upper() if p.supplier else ''
                inv_num = (p.invoice_number or f"PUR-{p.id}").strip().upper()
                books_map[(sup_gstin, inv_num)] = p

            matched_keys = set()
            recon_rows = []
            counts = {'matched': 0, 'mismatch': 0, 'missing_in_2b': 0, 'missing_in_books': 0}

            for pr in portal_rows:
                key = (pr['gstin'], pr['invoice_no'].upper())
                book_pur = books_map.get(key)
                if not book_pur and pr['invoice_no']:
                    # Fallback match by invoice number alone if supplier GSTIN wasn't recorded in Books
                    for bk, bp in books_map.items():
                        if bk[1] == pr['invoice_no'].upper() and bk not in matched_keys:
                            book_pur = bp
                            key = bk
                            break

                if book_pur:
                    matched_keys.add(key)
                    book_gst = round(float(book_pur.gst_amount or 0.0), 2)
                    diff = round(book_gst - pr['total_gst'], 2)
                    status = 'MATCHED' if abs(diff) <= 1.0 else 'MISMATCH'
                    counts['matched' if status == 'MATCHED' else 'mismatch'] += 1
                    recon_rows.append({
                        'status': status,
                        'gstin': pr['gstin'] or (book_pur.supplier.gstin if book_pur.supplier else '--'),
                        'supplier': pr['supplier_name'],
                        'invoice_no': pr['invoice_no'],
                        'book_total': float(book_pur.total_amount),
                        'book_gst': book_gst,
                        'portal_total': pr['total'],
                        'portal_gst': pr['total_gst'],
                        'diff': diff,
                    })
                else:
                    counts['missing_in_books'] += 1
                    recon_rows.append({
                        'status': 'MISSING_IN_BOOKS',
                        'gstin': pr['gstin'] or '--',
                        'supplier': pr['supplier_name'],
                        'invoice_no': pr['invoice_no'],
                        'book_total': 0.0,
                        'book_gst': 0.0,
                        'portal_total': pr['total'],
                        'portal_gst': pr['total_gst'],
                        'diff': round(-pr['total_gst'], 2),
                    })

            for bk, bp in books_map.items():
                if bk not in matched_keys:
                    counts['missing_in_2b'] += 1
                    recon_rows.append({
                        'status': 'MISSING_IN_2B',
                        'gstin': (bp.supplier.gstin if bp.supplier else '') or '--',
                        'supplier': bp.supplier.name if bp.supplier else 'Unregistered',
                        'invoice_no': bp.invoice_number or f"PUR-{bp.id}",
                        'book_total': float(bp.total_amount),
                        'book_gst': float(bp.gst_amount or 0.0),
                        'portal_total': 0.0,
                        'portal_gst': 0.0,
                        'diff': float(bp.gst_amount or 0.0),
                    })

            recon_results = {
                'rows': recon_rows,
                'counts': counts,
                'portal_count': len(portal_rows),
            }
        except Exception as e:
            messages.error(request, f"Could not parse GSTR-2B file: {str(e)}")

    from core.sandbox_gst import has_sandbox_api_configured, get_sandbox_credentials
    sandbox_creds = get_sandbox_credentials(business)
    context = {
        'business': business,
        'sandbox_api_configured': has_sandbox_api_configured(business),
        'sandbox_api_env': sandbox_creds['env'],
        'selected_month': selected_month,
        'active_tab': active_tab,
        'b2b_invoices': b2b_invoices,
        'b2c_invoices': b2c_invoices,
        'credit_notes': active_credit_notes,
        'debit_notes': active_debit_notes,
        'hsn_summary': hsn_summary,
        'doc_summary': doc_summary,
        'recon_results': recon_results,
        'gstr3b': {
            'outward_taxable': outward_taxable,
            'outward_igst': outward_igst,
            'outward_cgst': outward_cgst,
            'outward_sgst': outward_sgst,
            'itc_taxable': itc_taxable,
            'itc_igst': itc_igst,
            'itc_cgst': itc_cgst,
            'itc_sgst': itc_sgst,
            'net_igst': net_igst,
            'net_cgst': net_cgst,
            'net_sgst': net_sgst,
            'net_total_payable': net_total_payable,
        },
    }
    return render(request, 'core/gst_returns.html', context)




