from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse, HttpResponse
import json
import csv
import uuid
from .models import Product, Supplier, Purchase, PurchaseItem, DebitNote, DebitNoteItem
from django.contrib.auth.decorators import login_required
from core.decorators import role_required
from core.utils import filter_by_business, get_business, split_gst_components

@login_required(login_url='/accounts/login/')
@role_required(['ADMIN', 'CASHIER'])
def product_list(request):
    try:
        products = filter_by_business(Product.objects.all(), request)
    except Exception:
        # Dummy data
        products = [
            {'id': 1, 'sku': 'SKU001', 'name': 'Wireless Mouse', 'price': 25.00, 'stock_quantity': 4, 'min_stock_level': 5, 'is_low_stock': True},
            {'id': 2, 'sku': 'SKU002', 'name': 'Mechanical Keyboard', 'price': 120.00, 'stock_quantity': 15, 'min_stock_level': 5, 'is_low_stock': False},
            {'id': 3, 'sku': 'SKU003', 'name': 'USB-C Cable', 'price': 15.00, 'stock_quantity': 50, 'min_stock_level': 10, 'is_low_stock': False},
        ]
    return render(request, 'inventory/list.html', {'products': products})

def _validate_product_payload(business, post_data, exclude_product_id=None):
    item_type = (post_data.get('item_type') or 'PRODUCT').strip().upper()
    if item_type not in ('PRODUCT', 'SERVICE'):
        return None, 'Invalid item type.'

    name = (post_data.get('name') or '').strip()
    if not name:
        return None, 'Item name cannot be blank.'
    if len(name) > 200:
        return None, 'Item name cannot exceed 200 characters.'

    sku = (post_data.get('sku') or '').strip()
    if not sku:
        return None, 'SKU is required.'
    if len(sku) > 50:
        return None, 'SKU cannot exceed 50 characters.'

    dup_qs = Product.objects.filter(business=business, sku__iexact=sku)
    if exclude_product_id:
        dup_qs = dup_qs.exclude(id=exclude_product_id)
    if dup_qs.exists():
        return None, f"SKU '{sku}' already exists in your catalog."

    hsn_code = (post_data.get('hsn_code') or '').strip()
    if len(hsn_code) > 20:
        return None, 'HSN/SAC code cannot exceed 20 characters.'

    try:
        price = float(post_data.get('price'))
    except (TypeError, ValueError):
        return None, 'Price must be a valid number.'
    if price <= 0:
        return None, 'Price must be greater than ₹0.'

    raw_gst = post_data.get('gst_rate', '18')
    try:
        gst_rate = float(raw_gst if str(raw_gst).strip() != '' else 0)
    except (TypeError, ValueError):
        return None, 'GST rate must be a valid number.'
    if gst_rate < 0 or gst_rate > 100:
        return None, 'GST rate must be between 0% and 100%.'

    if item_type == 'PRODUCT':
        from decimal import Decimal, InvalidOperation
        raw_stock = post_data.get('stock', 0)
        try:
            stock_quantity = Decimal(str(raw_stock if str(raw_stock).strip() != '' else 0)).quantize(Decimal('0.001'))
        except (InvalidOperation, TypeError, ValueError):
            return None, 'Stock quantity must be a valid number.'
        if stock_quantity < 0:
            return None, 'Stock quantity cannot be negative.'

        raw_min = post_data.get('min_stock_level', 5)
        try:
            min_stock_level = Decimal(str(raw_min if str(raw_min).strip() != '' else 5)).quantize(Decimal('0.001'))
        except (InvalidOperation, TypeError, ValueError):
            return None, 'Low stock threshold must be a valid number.'
        if min_stock_level < 0:
            return None, 'Low stock threshold cannot be negative.'
    else:
        from decimal import Decimal, InvalidOperation
        stock_quantity = Decimal('0.000')
        min_stock_level = Decimal('0.000')

    name_ta = (post_data.get('name_ta') or '').strip()
    unit = (post_data.get('unit') or 'pcs').strip()[:20] or 'pcs'
    purchase_unit = (post_data.get('purchase_unit') or '').strip()[:20]
    raw_conv = post_data.get('conversion_factor', 1)
    try:
        conversion_factor = Decimal(str(raw_conv if str(raw_conv).strip() != '' else 1)).quantize(Decimal('0.001'))
    except (InvalidOperation, TypeError, ValueError):
        return None, 'Conversion factor must be a valid number.'
    if conversion_factor <= 0:
        return None, 'Conversion factor must be greater than 0.'

    return {
        'item_type': item_type,
        'name': name,
        'name_ta': name_ta or None,
        'unit': unit,
        'purchase_unit': purchase_unit,
        'conversion_factor': conversion_factor,
        'sku': sku,
        'hsn_code': hsn_code or None,
        'price': round(price, 2),
        'gst_rate': round(gst_rate, 2),
        'stock_quantity': stock_quantity,
        'min_stock_level': min_stock_level,
    }, None


@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
def add_product(request):
    if request.method == 'POST':
        try:
            business = get_business(request)
            parsed, err = _validate_product_payload(business, request.POST)
            if err:
                return JsonResponse({'status': 'error', 'message': err})

            product = Product.objects.create(
                business=business,
                name=parsed['name'],
                name_ta=parsed['name_ta'],
                sku=parsed['sku'],
                hsn_code=parsed['hsn_code'],
                item_type=parsed['item_type'],
                price=parsed['price'],
                stock_quantity=parsed['stock_quantity'],
                min_stock_level=parsed['min_stock_level'],
                unit=parsed['unit'],
                purchase_unit=parsed['purchase_unit'],
                conversion_factor=parsed['conversion_factor'],
                gst_rate=parsed['gst_rate'],
                image=request.FILES.get('image')
            )
            return JsonResponse({'status': 'success', 'id': product.id})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Invalid method'})

def _parse_purchase_items(request, business):
    raw_items = request.POST.get('items_json')
    if raw_items:
        items_payload = json.loads(raw_items)
    else:
        items_payload = [{
            'product_id': request.POST.get('product_id'),
            'quantity': request.POST.get('quantity', 1),
            'unit_cost': request.POST.get('unit_cost', 0.0),
            'gst_rate': request.POST.get('gst_rate', 0.0),
        }]

    if not isinstance(items_payload, list) or not items_payload:
        return None, 0.0, 0.0, 'Please add at least one product to the purchase invoice.'

    validated_items = []
    total = 0.0
    total_gst = 0.0
    business_products = filter_by_business(Product.objects.all(), request)
    from decimal import Decimal, InvalidOperation
    for idx, row in enumerate(items_payload):
        pid = row.get('product_id')
        new_name = (row.get('product_name') or '').strip()
        try:
            entered_qty = Decimal(str(row.get('quantity', 0) or 0)).quantize(Decimal('0.001'))
        except (InvalidOperation, TypeError, ValueError):
            return None, 0.0, 0.0, 'Quantity must be a valid number.'
        unit_cost = float(row.get('unit_cost', 0.0))
        unit_mode = (row.get('unit_mode') or 'base').strip().lower()

        if pid:
            product = business_products.get(id=pid)
            gst_rate = float(row.get('gst_rate', product.gst_rate or 0.0))
        elif new_name:
            item_type = (row.get('item_type') or 'PRODUCT').upper()
            if item_type not in ('PRODUCT', 'SERVICE'):
                item_type = 'PRODUCT'
            sku = (row.get('sku') or '').strip()
            if not sku:
                sku = f"SKU-{uuid.uuid4().hex[:6].upper()}"
            sell_price_raw = row.get('selling_price')
            sell_price = float(sell_price_raw) if sell_price_raw not in (None, '') else unit_cost
            if sell_price < 0:
                return None, 0.0, 0.0, f"Price for '{new_name}' cannot be negative."
            gst_rate = float(row.get('gst_rate', 0.0))
            min_stock = Decimal(str(row.get('min_stock_level') or 5)).quantize(Decimal('0.001')) if item_type == 'PRODUCT' else Decimal('0.000')
            unit = (row.get('unit') or 'pcs').strip()[:20] or 'pcs'
            purchase_unit = (row.get('purchase_unit') or '').strip()[:20]
            conv_factor = Decimal(str(row.get('conversion_factor') or 1)).quantize(Decimal('0.001'))
            if conv_factor <= 0:
                conv_factor = Decimal('1.000')
            hsn_code = (row.get('hsn_code') or '').strip() or None
            name_ta = (row.get('name_ta') or '').strip() or None
            image_file = request.FILES.get(f'item_image_{idx}')
            product = Product.objects.create(
                business=business,
                name=new_name,
                name_ta=name_ta,
                sku=sku,
                hsn_code=hsn_code,
                price=round(sell_price, 2),
                gst_rate=round(gst_rate, 2),
                stock_quantity=Decimal('0.000'),
                min_stock_level=max(Decimal('0.000'), min_stock),
                unit=unit,
                purchase_unit=purchase_unit,
                conversion_factor=conv_factor,
                image=image_file,
                item_type=item_type,
            )
        else:
            return None, 0.0, 0.0, 'Please select an existing product or enter a new product/service name for every row.'

        if entered_qty <= 0:
            return None, 0.0, 0.0, f"Quantity for '{product.name}' must be greater than 0."
        if unit_cost < 0:
            return None, 0.0, 0.0, f"Unit cost for '{product.name}' cannot be negative."
        if gst_rate < 0:
            return None, 0.0, 0.0, f"GST rate for '{product.name}' cannot be negative."

        conv = Decimal(str(product.conversion_factor or 1))
        if unit_mode == 'purchase' and conv > 0 and conv != 1:
            base_qty = (entered_qty * conv).quantize(Decimal('0.001'))
            base_unit_cost = round(unit_cost / float(conv), 2)
        else:
            base_qty = entered_qty
            base_unit_cost = round(unit_cost, 2)

        line_taxable = float(entered_qty) * unit_cost
        line_gst = round(line_taxable * (gst_rate / 100.0), 2)
        line_total = round(line_taxable + line_gst, 2)
        total += line_total
        total_gst += line_gst
        validated_items.append({
            'product': product,
            'quantity': base_qty,
            'unit_cost': base_unit_cost,
            'gst_rate': round(gst_rate, 2),
            'gst_amount': line_gst,
            'total': line_total,
        })
    return validated_items, round(total, 2), round(total_gst, 2), None


@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
def add_purchase(request):
    if request.method == 'POST':
        try:
            from django.db import transaction
            business = get_business(request)
            supplier_id = request.POST.get('supplier_id')
            supplier = filter_by_business(Supplier.objects.all(), request).filter(id=supplier_id).first() if supplier_id else None

            with transaction.atomic():
                validated_items, total, total_gst, err = _parse_purchase_items(request, business)
                if err:
                    raise ValueError(err)

                gst_mode = (request.POST.get('gst_mode') or 'auto').strip().lower()
                force_igst = True if gst_mode == 'igst' else (False if gst_mode == 'cgst_sgst' else None)
                cgst, sgst, igst, is_igst = split_gst_components(
                    business,
                    total_gst,
                    party_gstin=supplier.gstin if supplier else None,
                    force_igst=force_igst,
                )

                purchase = Purchase.objects.create(
                    business=business,
                    supplier=supplier,
                    payment_method=request.POST.get('payment_method', 'CASH'),
                    invoice_number=(request.POST.get('invoice_number') or '').strip() or None,
                    total_amount=total,
                    gst_amount=total_gst,
                    cgst_amount=cgst,
                    sgst_amount=sgst,
                    igst_amount=igst,
                    is_igst=is_igst,
                )
                for item in validated_items:
                    item['product'].refresh_from_db()
                    PurchaseItem.objects.create(
                        purchase=purchase,
                        product=item['product'],
                        quantity=item['quantity'],
                        unit_cost=item['unit_cost'],
                        gst_rate=item['gst_rate'],
                        gst_amount=item['gst_amount'],
                        total=item['total'],
                    )

            return JsonResponse({'status': 'success', 'purchase_id': purchase.id, 'items_count': len(validated_items)})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Invalid method'})


@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
def edit_purchase(request, purchase_id):
    purchase = get_object_or_404(filter_by_business(Purchase.objects.all(), request), id=purchase_id)
    if request.method == 'GET':
        items = [
            {
                'product_id': it.product_id,
                'product_name': it.product.name,
                'sku': it.product.sku,
                'unit_cost': float(it.unit_cost),
                'quantity': it.quantity,
                'gst_rate': float(it.gst_rate),
            }
            for it in purchase.items.select_related('product').all()
        ]
        return JsonResponse({
            'status': 'success',
            'purchase': {
                'id': purchase.id,
                'supplier_id': purchase.supplier_id or '',
                'invoice_number': purchase.invoice_number or '',
                'payment_method': purchase.payment_method,
                'is_igst': purchase.is_igst,
                'items': items,
            }
        })

    if request.method == 'POST':
        try:
            from django.db import transaction
            business = get_business(request)
            supplier_id = request.POST.get('supplier_id')
            supplier = filter_by_business(Supplier.objects.all(), request).filter(id=supplier_id).first() if supplier_id else None

            validated_items, total, total_gst, err = _parse_purchase_items(request, business)
            if err:
                return JsonResponse({'status': 'error', 'message': err})

            gst_mode = (request.POST.get('gst_mode') or 'auto').strip().lower()
            force_igst = True if gst_mode == 'igst' else (False if gst_mode == 'cgst_sgst' else None)
            cgst, sgst, igst, is_igst = split_gst_components(
                business,
                total_gst,
                party_gstin=supplier.gstin if supplier else None,
                force_igst=force_igst,
            )

            with transaction.atomic():
                for old_item in purchase.items.select_related('product').all():
                    if old_item.product.item_type == 'PRODUCT':
                        from decimal import Decimal
                        old_item.product.stock_quantity = max(Decimal('0.000'), Decimal(str(old_item.product.stock_quantity)) - Decimal(str(old_item.quantity)))
                        old_item.product.save()
                purchase.items.all().delete()

                purchase.supplier = supplier
                purchase.payment_method = request.POST.get('payment_method', 'CASH')
                purchase.invoice_number = (request.POST.get('invoice_number') or '').strip() or None
                purchase.total_amount = total
                purchase.gst_amount = total_gst
                purchase.cgst_amount = cgst
                purchase.sgst_amount = sgst
                purchase.igst_amount = igst
                purchase.is_igst = is_igst
                purchase.save()

                for item in validated_items:
                    item['product'].refresh_from_db()
                    PurchaseItem.objects.create(
                        purchase=purchase,
                        product=item['product'],
                        quantity=item['quantity'],
                        unit_cost=item['unit_cost'],
                        gst_rate=item['gst_rate'],
                        gst_amount=item['gst_amount'],
                        total=item['total'],
                    )

            return JsonResponse({'status': 'success', 'purchase_id': purchase.id})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Invalid method'})


@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
def delete_purchase(request, purchase_id):
    if request.method == 'POST':
        try:
            from django.db import transaction
            purchase = get_object_or_404(filter_by_business(Purchase.objects.all(), request), id=purchase_id)
            with transaction.atomic():
                for old_item in purchase.items.select_related('product').all():
                    if old_item.product.item_type == 'PRODUCT':
                        from decimal import Decimal
                        old_item.product.stock_quantity = max(Decimal('0.000'), Decimal(str(old_item.product.stock_quantity)) - Decimal(str(old_item.quantity)))
                        old_item.product.save()
                purchase.delete()
            return JsonResponse({'status': 'success'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Invalid method'})


@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
def add_supplier(request):
    if request.method == 'POST':
        try:
            business = get_business(request)
            name = (request.POST.get('name') or '').strip()
            if not name:
                return JsonResponse({'status': 'error', 'message': 'Supplier name is required.'})
            if Supplier.objects.filter(business=business, name__iexact=name).exists():
                return JsonResponse({'status': 'error', 'message': f"Supplier '{name}' already exists."})

            sup = Supplier.objects.create(
                business=business,
                name=name,
                phone=(request.POST.get('phone') or '').strip() or None,
                email=(request.POST.get('email') or '').strip() or None,
                gstin=(request.POST.get('gstin') or '').strip().upper() or None,
            )
            return JsonResponse({'status': 'success', 'supplier': {'id': sup.id, 'name': sup.name}})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Invalid method'})

@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
def edit_product(request, product_id):
    if request.method == 'POST':
        try:
            business = get_business(request)
            product = get_object_or_404(filter_by_business(Product.objects.all(), request), id=product_id)
            parsed, err = _validate_product_payload(business, request.POST, exclude_product_id=product.id)
            if err:
                return JsonResponse({'status': 'error', 'message': err})

            product.name = parsed['name']
            product.name_ta = parsed['name_ta']
            product.sku = parsed['sku']
            product.hsn_code = parsed['hsn_code']
            product.item_type = parsed['item_type']
            product.price = parsed['price']
            product.stock_quantity = parsed['stock_quantity']
            product.min_stock_level = parsed['min_stock_level']
            product.unit = parsed['unit']
            product.purchase_unit = parsed['purchase_unit']
            product.conversion_factor = parsed['conversion_factor']
            product.gst_rate = parsed['gst_rate']
            if request.FILES.get('image'):
                product.image = request.FILES.get('image')
            product.save()
            return JsonResponse({'status': 'success'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Invalid method'})

@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
def delete_product(request, product_id):
    if request.method == 'POST':
        try:
            from django.db import transaction
            from billing.models import InvoiceItem, QuotationItem
            product = get_object_or_404(filter_by_business(Product.objects.all(), request), id=product_id)
            with transaction.atomic():
                InvoiceItem.objects.filter(product=product).update(product_name=product.name)
                QuotationItem.objects.filter(product=product).update(product_name=product.name)
                product.delete()
            return JsonResponse({'status': 'success'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Invalid method'})

@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
def export_inventory(request):
    try:
        products = filter_by_business(Product.objects.all(), request).order_by('name')
        
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = 'attachment; filename="inventory_export.csv"'
        response.write('\ufeff')
        
        writer = csv.writer(response)
        writer.writerow(['SKU', 'Item Type', 'Item Name', 'Price (INR)', 'Stock Quantity', 'HSN/SAC Code', 'GST Rate (%)'])
        
        for p in products:
            writer.writerow([
                p.sku,
                p.get_item_type_display(),
                p.name,
                p.price,
                p.stock_quantity if p.item_type == 'PRODUCT' else 'N/A',
                p.hsn_code or '--',
                p.gst_rate
            ])
            
        return response
    except Exception as e:
        return HttpResponse(f"Error exporting inventory: {str(e)}", status=500)


@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
def add_debit_note(request):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Invalid method'})
    try:
        from django.db import transaction
        business = get_business(request)
        purchase_id = request.POST.get('purchase_id')
        purchase = filter_by_business(Purchase.objects.all(), request).filter(id=purchase_id).first() if purchase_id else None
        supplier = purchase.supplier if purchase else None
        if not supplier and request.POST.get('supplier_id'):
            supplier = filter_by_business(Supplier.objects.all(), request).filter(id=request.POST.get('supplier_id')).first()

        items_payload = json.loads(request.POST.get('items_json') or '[]')
        if not items_payload:
            return JsonResponse({'status': 'error', 'message': 'Please add at least one item to the Debit Note.'})

        deduct_stock = request.POST.get('deduct_stock', 'true').lower() == 'true'
        reason = (request.POST.get('reason') or 'Purchase Return / Rate Difference').strip()
        note_number = (request.POST.get('note_number') or '').strip()

        business_products = filter_by_business(Product.objects.all(), request)
        subtotal = 0.0
        total_gst = 0.0
        parsed_rows = []
        from decimal import Decimal, InvalidOperation
        for row in items_payload:
            pid = row.get('product_id')
            try:
                qty = Decimal(str(row.get('quantity', 0) or 0)).quantize(Decimal('0.001'))
            except (InvalidOperation, TypeError, ValueError):
                return JsonResponse({'status': 'error', 'message': 'Quantity must be a valid number.'})
            unit_cost = float(row.get('unit_cost', 0.0))
            gst_rate = float(row.get('gst_rate', 0.0))
            if qty <= 0 or unit_cost < 0 or gst_rate < 0:
                return JsonResponse({'status': 'error', 'message': 'Invalid quantity, cost, or GST rate.'})
            product = business_products.filter(id=pid).first() if pid else None
            line_sub = round(float(qty) * unit_cost, 2)
            line_gst = round(line_sub * (gst_rate / 100.0), 2)
            subtotal += line_sub
            total_gst += line_gst
            parsed_rows.append({
                'product': product,
                'product_name': product.name if product else (row.get('product_name') or 'Item'),
                'quantity': qty,
                'unit_cost': round(unit_cost, 2),
                'gst_rate': round(gst_rate, 2),
                'gst_amount': line_gst,
                'total': round(line_sub + line_gst, 2),
            })

        note_total = round(subtotal + total_gst, 2)
        if purchase:
            already_debited = sum(
                float(d.total_amount or 0)
                for d in DebitNote.objects.filter(purchase=purchase).exclude(status='CANCELLED')
            )
            remaining_pur = round(float(purchase.total_amount or 0) - already_debited, 2)
            if note_total > remaining_pur + 0.05:
                return JsonResponse({
                    'status': 'error',
                    'message': f"Debit Note total (₹{note_total:.2f}) exceeds remaining purchase value (₹{max(0.0, remaining_pur):.2f})."
                })

        force_igst = True if (purchase and purchase.is_igst) else None
        cgst, sgst, igst, is_igst = split_gst_components(
            business,
            total_gst,
            party_gstin=supplier.gstin if supplier else None,
            force_igst=force_igst,
        )

        with transaction.atomic():
            dn = DebitNote.objects.create(
                business=business,
                purchase=purchase,
                supplier=supplier,
                note_number=note_number or f"DN-{DebitNote.objects.filter(business=business).count() + 1}",
                reason=reason,
                subtotal=round(subtotal, 2),
                cgst_amount=cgst,
                sgst_amount=sgst,
                igst_amount=igst,
                gst_amount=round(total_gst, 2),
                total_amount=round(subtotal + total_gst, 2),
                is_igst=is_igst,
                deduct_stock=deduct_stock,
                status='DRAFT',
            )
            for item in parsed_rows:
                DebitNoteItem.objects.create(
                    debit_note=dn,
                    product=item['product'],
                    product_name=item['product_name'],
                    quantity=item['quantity'],
                    unit_cost=item['unit_cost'],
                    gst_rate=item['gst_rate'],
                    gst_amount=item['gst_amount'],
                    total=item['total'],
                )

        return JsonResponse({'status': 'success', 'debit_note_id': dn.id})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)})


@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
def issue_debit_note(request, note_id):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Invalid method'})
    try:
        from django.db import transaction
        from decimal import Decimal
        dn = get_object_or_404(filter_by_business(DebitNote.objects.all(), request), id=note_id)
        if dn.status != 'DRAFT':
            return JsonResponse({'status': 'error', 'message': 'Only Draft Debit Notes can be issued.'})
        with transaction.atomic():
            if dn.deduct_stock:
                for it in dn.items.select_related('product').all():
                    if it.product and it.product.item_type == 'PRODUCT':
                        qty = Decimal(str(it.quantity)).quantize(Decimal('0.001'))
                        avail = Decimal(str(it.product.stock_quantity or 0))
                        it.product.stock_quantity = max(Decimal('0.000'), avail - qty)
                        it.product.save()
            dn.status = 'ACTIVE'
            dn.save(update_fields=['status'])
        return JsonResponse({'status': 'success'})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)})


@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
def cancel_debit_note(request, note_id):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Invalid method'})
    try:
        from django.db import transaction
        from decimal import Decimal
        dn = get_object_or_404(filter_by_business(DebitNote.objects.all(), request), id=note_id)
        if dn.status != 'ACTIVE':
            return JsonResponse({'status': 'error', 'message': 'Only Issued Debit Notes can be cancelled.'})
        with transaction.atomic():
            if dn.deduct_stock:
                for it in dn.items.select_related('product').all():
                    if it.product and it.product.item_type == 'PRODUCT':
                        it.product.stock_quantity = Decimal(str(it.product.stock_quantity)) + Decimal(str(it.quantity))
                        it.product.save()
            dn.status = 'CANCELLED'
            dn.save(update_fields=['status'])
        return JsonResponse({'status': 'success'})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)})


@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
def delete_debit_note(request, note_id):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Invalid method'})
    try:
        dn = get_object_or_404(filter_by_business(DebitNote.objects.all(), request), id=note_id)
        if dn.status != 'DRAFT':
            return JsonResponse({'status': 'error', 'message': 'Only Draft Debit Notes can be deleted. Use Cancel for Issued notes.'})
        dn.delete()
        return JsonResponse({'status': 'success'})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)})


@login_required(login_url='/accounts/login/')
@role_required(['ADMIN'])
def view_debit_note(request, pk):
    dn = get_object_or_404(filter_by_business(DebitNote.objects.select_related('business', 'supplier', 'purchase').prefetch_related('items'), request), pk=pk)
    return render(request, 'core/gst_note_detail.html', {
        'note': dn,
        'note_kind': 'DEBIT',
        'title': f"Debit Note {dn.note_number or f'DN-{dn.id}'}",
        'party': dn.supplier,
        'ref_label': f"PUR-{dn.purchase.id}" if dn.purchase else '--',
        'items': dn.items.all(),
    })


