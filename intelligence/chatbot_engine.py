import os
from datetime import date, timedelta
from django.utils import timezone
from django.db.models import Sum, Count, Q
from django.contrib.auth.models import User
from inventory.models import Product, Batch
from billing.models import Invoice, Customer, InvoiceItem
from core.utils import filter_by_business

def route_chatbot_query(user, business, query_text):
    """
    Parse natural language query, respect role boundaries, execute database lookups,
    and formulate a beautifully formatted response.
    """
    query = query_text.lower().strip()
    user_role = user.profile.role if (user and hasattr(user, 'profile') and user.profile) else 'CASHIER'
    
    # Super Admin specific intents
    if user_role == 'SUPER_ADMIN':
        # 1. Pending Demos Intent
        if any(k in query for k in ['pending demo', 'demo request', 'trials pending']):
            from core.models import DemoRequest
            demos = DemoRequest.objects.filter(status='PENDING').order_by('-created_at')
            if demos.exists():
                msg = f"✨ **Pending Demo Requests ({demos.count()} requests):**\n\n"
                msg += "| Business | Owner | Email | Phone |\n| :--- | :--- | :--- | :--- |\n"
                payload = []
                for d in demos:
                    msg += f"| {d.business_name} | {d.owner_name} | {d.email} | {d.phone} |\n"
                    payload.append({'business': d.business_name, 'owner': d.owner_name, 'email': d.email})
                return {
                    'message': msg,
                    'is_system_data': True,
                    'data_payload': payload,
                    'suggestions': ["Show pending payments", "Show active plans"]
                }
            return {
                'message': "✅ There are no pending demo requests at the moment.",
                'is_system_data': False,
                'suggestions': ["Show pending payments", "Show active plans"]
            }

        # 2. Pending Payments (System-wide UPI Verification)
        if any(k in query for k in ['pending payment', 'verify payment', 'upi verification']):
            from core.models import SubscriptionPayment
            payments = SubscriptionPayment.objects.filter(status='PENDING').order_by('-created_at')
            if payments.exists():
                msg = f"💳 **Pending UPI Payments ({payments.count()} payments):**\n\n"
                msg += "| Business | Plan | Amount | UTR Number |\n| :--- | :--- | :--- | :--- |\n"
                payload = []
                for p in payments:
                    msg += f"| {p.business.name} | {p.plan.name} | Rs. {p.amount} | `{p.upi_utr_number}` |\n"
                    payload.append({'business': p.business.name, 'plan': p.plan.name, 'amount': float(p.amount), 'utr': p.upi_utr_number})
                return {
                    'message': msg,
                    'is_system_data': True,
                    'data_payload': payload,
                    'suggestions': ["Show pending demo requests", "Show active plans"]
                }
            return {
                'message': "✅ No subscription payments are pending verification.",
                'is_system_data': False,
                'suggestions': ["Show pending demo requests", "Show active plans"]
            }

        # 3. Active Plans Intent
        if any(k in query for k in ['active plan', 'plans report', 'plan usage']):
            from core.models import Business, Plan
            plans = Plan.objects.annotate(business_count=Count('businesses'))
            msg = "📋 **Subscription Plans Report:**\n\n"
            msg += "| Plan Name | Cashier Limit | Subscribed Shops |\n| :--- | :--- | :---: |\n"
            payload = []
            for p in plans:
                limit = "Unlimited" if p.max_cashiers == -1 else p.max_cashiers
                msg += f"| **{p.name}** | {limit} | **{p.business_count}** |\n"
                payload.append({'plan': p.name, 'count': p.business_count})
            return {
                'message': msg,
                'is_system_data': True,
                'data_payload': payload,
                'suggestions': ["Show pending demo requests", "Show pending payments"]
            }

    # 1. Enforce Role-based Data Access Control
    restricted_keywords = ['profit', 'margin', 'ledger', 'financial', 'tax', 'all cashiers', 'staff salary', 'subscription']
    is_asking_restricted = any(keyword in query for keyword in restricted_keywords)
    
    if user_role == 'CASHIER' and is_asking_restricted:
        return {
            'message': (
                "⚠️ **Access Restricted:** As a Staff Cashier, you do not have permission "
                "to view global shop profit margins or general ledger summaries. "
                "You can ask me about **low stock products**, **today's sales counts**, "
                "or **look up a product price**!"
            ),
            'is_system_data': False,
            'suggestions': ["Today's sales count", "Low stock products", "Price of mouse"]
        }

    # 2. Today's Sales Intent
    if any(k in query for k in ['today\'s sales', 'today sales', 'sales today', 'revenue today', 'sales count today']):
        today_start = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
        invoices = Invoice.objects.filter(business=business, date__gte=today_start, status='PAID')
        
        # Staff can only see their own sales if restricted, or general sales totals if cashier
        if user_role == 'CASHIER':
            invoices = invoices.filter(user=user)
            
        summary = invoices.aggregate(total=Sum('total_amount'), count=Count('id'))
        total_sales = summary['total'] or 0.00
        sales_count = summary['count'] or 0
        
        msg = f"📊 **Today's Sales Summary:**\n\n"
        if user_role == 'CASHIER':
            msg += f"You have processed **{sales_count} invoices** today for a total of **₹{total_sales:.2f}**."
        else:
            msg += f"Your store processed **{sales_count} invoices** today, generating a total revenue of **₹{total_sales:.2f}**."
            
        return {
            'message': msg,
            'is_system_data': True,
            'data_payload': {
                'total_sales': float(total_sales),
                'invoice_count': sales_count,
                'timeframe': 'Today'
            },
            'suggestions': ["Low stock products", "Pending payments", "Top selling products"]
        }

    # 3. Low Stock Intent
    if any(k in query for k in ['low stock', 'out of stock', 'stock warning', 'run out', 'low in stock']):
        if not business.low_stock_alerts_enabled:
            return {
                'message': "🔕 Low stock alerts are currently turned **OFF** in Organization Settings.",
                'is_system_data': False,
                'suggestions': ["Top selling products", "Today's sales"]
            }
        from django.db.models import F
        products = Product.objects.filter(
            business=business,
            item_type='PRODUCT',
            stock_quantity__lte=F('min_stock_level')
        ).order_by('stock_quantity')
        
        if products.exists():
            msg = "⚠️ **Low Stock Alert (Per-Product Thresholds):**\n\n"
            msg += "| Product Name | SKU | Stock Qty | Threshold |\n| :--- | :--- | :--- | :--- |\n"
            payload_list = []
            for p in products:
                msg += f"| {p.name} | `{p.sku}` | **{p.stock_quantity}** | {p.min_stock_level} |\n"
                payload_list.append({'name': p.name, 'sku': p.sku, 'stock': p.stock_quantity, 'threshold': p.min_stock_level})
            msg += "\n💡 *Suggested action: Please generate a purchase order soon to replenish these items.*"
            return {
                'message': msg,
                'is_system_data': True,
                'data_payload': payload_list,
                'suggestions': ["Suggest restocking quantity", "Top selling products", "Today's sales"]
            }
        else:
            return {
                'message': "✅ All products are perfectly stocked above your low-stock threshold level!",
                'is_system_data': False,
                'suggestions': ["Top selling products", "Today's sales"]
            }

    # 4. Top Selling Products Intent
    if any(k in query for k in ['top selling', 'best seller', 'most popular', 'top products']):
        cutoff_30 = timezone.now() - timedelta(days=30)
        sales = InvoiceItem.objects.filter(
            product__business=business,
            invoice__date__gte=cutoff_30,
            invoice__status='PAID'
        ).values('product_id', 'product__name', 'product__sku').annotate(
            units_sold=Sum('quantity'),
            revenue=Sum('total_price')
        ).order_by('-units_sold')[:5]
        
        if sales.exists():
            msg = "🔥 **Top 5 Selling Products (Last 30 Days):**\n\n"
            msg += "| Rank | Product Name | Units Sold | Total Revenue |\n| :---: | :--- | :---: | :---: |\n"
            payload_list = []
            for idx, entry in enumerate(sales, 1):
                msg += f"| {idx} | {entry['product__name']} | **{entry['units_sold']}** | ₹{entry['revenue']:.2f} |\n"
                payload_list.append({
                    'rank': idx,
                    'name': entry['product__name'],
                    'units_sold': entry['units_sold'],
                    'revenue': float(entry['revenue'])
                })
            return {
                'message': msg,
                'is_system_data': True,
                'data_payload': payload_list,
                'suggestions': ["Low stock products", "Pending payments", "Last month report"]
            }
        else:
            return {
                'message': "No sales recorded in the past 30 days. Let's record some invoice checkouts!",
                'is_system_data': False,
                'suggestions': ["Low stock products", "Today's sales"]
            }

    # 5. Pending Payments Intent
    if any(k in query for k in ['pending payment', 'unpaid', 'pending invoices', 'debts', 'unpaid bills']):
        invoices = Invoice.objects.filter(business=business, status='PENDING').order_by('-date')
        
        if invoices.exists():
            count = invoices.count()
            total_pending = invoices.aggregate(Sum('total_amount'))['total_amount__sum'] or 0.00
            msg = f"⏳ **Pending Invoices Alert:**\n"
            msg += f"There are currently **{count} pending invoices** awaiting cash/UPI clearance, totaling **₹{total_pending:.2f}**.\n\n"
            msg += "| Bill No | Customer | Date | Amount |\n| :--- | :--- | :---: | :---: |\n"
            payload_list = []
            for inv in invoices[:5]:
                cust_name = inv.customer.name if inv.customer else 'Walk-in'
                msg += f"| INV-{inv.id} | {cust_name} | {inv.date.strftime('%Y-%m-%d')} | **₹{inv.total_amount:.2f}** |\n"
                payload_list.append({'id': inv.id, 'customer': cust_name, 'date': str(inv.date.date()), 'amount': float(inv.total_amount)})
            if count > 5:
                msg += f"| ... | and {count-5} more items | ... | ... |\n"
            return {
                'message': msg,
                'is_system_data': True,
                'data_payload': payload_list,
                'suggestions': ["Today's sales", "Low stock products", "Top selling products"]
            }
        else:
            return {
                'message': "🎉 Excellent! There are no pending or unpaid invoices on the system.",
                'is_system_data': False,
                'suggestions': ["Today's sales", "Low stock products"]
            }

    # 6. Last Month Report Intent
    if any(k in query for k in ['last month report', 'previous month', 'monthly summary', 'report last month']):
        # Access control check
        if user_role == 'CASHIER':
            return {
                'message': "⚠️ **Access Restricted:** Detailed historical ledger summaries are restricted to store Administrators.",
                'is_system_data': False,
                'suggestions': ["Today's sales", "Low stock products"]
            }
            
        local_now = timezone.localtime()
        this_month_start_dt = local_now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        last_month_end_dt = this_month_start_dt - timedelta(days=1)
        last_month_start_dt = last_month_end_dt.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        
        invoices = Invoice.objects.filter(
            business=business,
            date__gte=last_month_start_dt,
            date__lt=this_month_start_dt,
            status='PAID'
        )
        
        summary = invoices.aggregate(
            total_sales=Sum('total_amount'),
            tax=Sum('gst_amount'),
            count=Count('id')
        )
        
        total_rev = summary['total_sales'] or 0.00
        total_tax = summary['tax'] or 0.00
        inv_count = summary['count'] or 0
        avg_basket = float(total_rev) / float(inv_count) if inv_count > 0 else 0.00
        
        msg = (
            f"📅 **Sales Ledger Report (Last Month: {last_month_start_dt.strftime('%B %Y')}):**\n\n"
            f"📈 **Total Revenue Generated:** ₹{total_rev:.2f}\n"
            f"💼 **Tax Collected (GST):** ₹{total_tax:.2f}\n"
            f"🧾 **Invoices Processed:** {inv_count} bills\n"
            f"🛒 **Average Invoice Value:** ₹{avg_basket:.2f}\n\n"
            f"💡 *Insights: Average basket size indicates robust checkout activity.*"
        )
        
        return {
            'message': msg,
            'is_system_data': True,
            'data_payload': {
                'revenue': float(total_rev),
                'tax': float(total_tax),
                'bills': inv_count,
                'average': avg_basket
            },
            'suggestions': ["Top selling products", "Low stock products", "Today's sales"]
        }

    # 7. Restocking suggestions
    if any(k in query for k in ['restock', 'replenish', 'suggest restock', 'restocking guide']):
        from .utils import get_demand_forecasts
        forecasts = get_demand_forecasts(business)
        restock_needed = [f for f in forecasts if f['suggested_restock'] > 0]
        
        if restock_needed:
            msg = "📋 **Restocking Quantity Recommendations:**\n\n"
            msg += "| Product | Current Stock | Forecast Sales (30d) | Restock Quantity |\n| :--- | :---: | :---: | :---: |\n"
            payload_list = []
            for f in restock_needed[:5]:
                msg += f"| {f['product'].name} | {f['product'].stock_quantity} | {f['expected_sales_next_month']} units | **+{f['suggested_restock']}** |\n"
                payload_list.append({'name': f['product'].name, 'stock': f['product'].stock_quantity, 'forecast': f['expected_sales_next_month'], 'suggested': f['suggested_restock']})
            return {
                'message': msg,
                'is_system_data': True,
                'data_payload': payload_list,
                'suggestions': ["Low stock products", "Today's sales"]
            }
        else:
            return {
                'message': "✅ Current stock quantities are completely sufficient to cover next month's predicted sales demand!",
                'is_system_data': False,
                'suggestions': ["Today's sales", "Top selling products"]
            }

    # 8. Look up product details/pricing
    if any(k in query for k in ['price of', 'price check', 'look up', 'search product', 'find stock', 'price']):
        # Extract product name candidates
        clean_query = query.replace('price of', '').replace('look up', '').replace('search', '').replace('find', '').replace('product', '').strip()
        if len(clean_query) >= 3:
            products = Product.objects.filter(business=business, name__icontains=clean_query)
            if products.exists():
                msg = "🔍 **Product Lookup Results:**\n\n"
                msg += "| Name | SKU | Price | Stock |\n| :--- | :--- | :---: | :---: |\n"
                payload_list = []
                for p in products[:5]:
                    msg += f"| {p.name} | `{p.sku}` | ₹{p.price:.2f} | {p.stock_quantity} units |\n"
                    payload_list.append({'name': p.name, 'sku': p.sku, 'price': float(p.price), 'stock': p.stock_quantity})
                return {
                    'message': msg,
                    'is_system_data': True,
                    'data_payload': payload_list,
                    'suggestions': ["Low stock products", "Today's sales"]
                }
                
        return {
            'message': f"I couldn't locate any products matching '{clean_query}'. Please try typing the exact name.",
            'is_system_data': False,
            'suggestions': ["Low stock products", "Today's sales"]
        }

    # 9. Dynamic Role-Based AI Responder Powered by Groq Cloud
    groq_response = query_groq_ai(user, business, query_text)
    if groq_response:
        return groq_response

    # 10. Local natural conversational responder (Offline / Fallback)
    greetings = ['hi', 'hello', 'hey', 'greetings', 'help', 'who are you']
    if any(g in query for g in greetings):
        return {
            'message': (
                f"👋 Hello **{user.username}**! I am your **RetailPos AI Assistant**.\n\n"
                "I can answer retail questions and fetch live data in real-time according to your role:\n"
                "* 📊 *'Show today's sales'*\n"
                "* ⚠️ *'Which products are low in stock?'*\n"
                "* ⏳ *'Are there any pending payments?'*\n"
                "* 🔥 *'What are our top selling products?'*\n\n"
                "How can I assist you in your shop operations today?"
            ),
            'is_system_data': False,
            'suggestions': ["Today's sales", "Low stock products", "Pending payments"]
        }
        
    return {
        'message': (
            "I couldn't quite map that request to a database report. "
            "Try asking one of our standard business queries: "
            "**Today's sales**, **Low stock warnings**, **Top selling items**, "
            "or **Pending payments**!"
        ),
        'is_system_data': False,
        'suggestions': ["Today's sales", "Low stock products", "Pending payments"]
    }


def query_groq_ai(user, business, query_text):
    """
    Query Groq Cloud LLM API with strict role-based constraints, live store grounding,
    and bilingual English/Tamil intelligence.
    """
    import requests
    from django.conf import settings
    
    api_key = getattr(settings, 'GROQ_API_KEY', None) or os.environ.get('GROQ_API_KEY', '')
    if not api_key:
        return None
        
    user_role = user.profile.role if (user and hasattr(user, 'profile') and user.profile) else 'CASHIER'
    business_name = business.name if business else 'Zenelait Retail Billing Network'
    
    # Construct Role-Specific System Instructions & Strict Boundaries
    if user_role == 'SUPER_ADMIN':
        role_instructions = (
            "You are the executive AI Assistant for the SUPER ADMIN of the Zenelait Billing System platform. "
            "You have complete visibility across the entire multi-tenant software network. "
            "PERMISSIONS: You can discuss platform-wide metrics, business onboarding, subscription tiers, "
            "system health, GST policies, cloud deployment, and strategic administrative decisions. "
            "Provide insightful, professional, and authoritative guidance."
        )
        suggestions = ["Show pending demo requests", "Show pending payments", "Platform revenue tips"]
    elif user_role == 'ADMIN':
        total_prods = Product.objects.filter(business=business).count() if business else 0
        role_instructions = (
            f"You are the intelligent business co-pilot for the SHOP OWNER (ADMIN) of '{business_name}'. "
            f"STORE CONTEXT: You represent '{business_name}', which has {total_prods} catalog products. "
            "PERMISSIONS: You can advise on store profitability, pricing strategies, inventory turnover, "
            "staff performance, supplier procurement, GST calculations, festival promotions, and customer retention. "
            "SECURITY BOUNDARY: Do NOT disclose confidential data about other competing shops in the network "
            "or internal Super Admin core system credentials."
        )
        suggestions = ["Today's sales", "Low stock products", "How to increase margins"]
    else: # CASHIER
        role_instructions = (
            f"You are the friendly AI Assistant for a FRONT-DESK CASHIER at '{business_name}'. "
            "PERMISSIONS: You can assist with POS counter operations, barcode scanning best practices, "
            "speeding up customer checkout, explaining product specifications, thermal receipt printing, "
            "customer loyalty registration, and polite retail etiquette. "
            "STRICT SECURITY RESTRICTION: The user is a CASHIER. You are STRICTLY FORBIDDEN from revealing "
            "store net profit margins, store tax filings/GST ledgers, vendor wholesale purchase costs, "
            "owner confidential balance sheets, other staff salaries, or business subscription plans. "
            "RULE: If the CASHIER asks about any restricted financial topic (profits, margins, ledgers, wholesale costs, taxes), "
            "you MUST politely decline and state: 'As a Cashier, you do not have permission to view store-wide profit margins, "
            "financial ledgers, or owner accounts. Please consult your store administrator.'"
        )
        suggestions = ["Barcode scan tips", "Check product price", "Fast checkout guide"]

    system_prompt = (
        f"{role_instructions}\n\n"
        "COMMUNICATION RULES:\n"
        "1. Answer clearly, accurately, and politely in Markdown format (use bolding, bullet points, or clean tables when helpful).\n"
        "2. LANGUAGE MATCHING: If the user asks in Tamil (or Romanized Tamil / Thanglish), reply in fluent, natural, professional Tamil. If in English, reply in English.\n"
        "3. Keep answers concise, actionable, and directly relevant to retail store operations."
    )

    models_to_try = [
        getattr(settings, 'GROQ_MODEL', 'openai/gpt-oss-120b'),
        'llama-3.3-70b-versatile',
        'qwen/qwen3.8-27b',
        'openai/gpt-oss-20b'
    ]
    
    url = 'https://api.groq.com/openai/v1/chat/completions'
    headers = {
        'Authorization': f'Bearer {api_key}',
        'Content-Type': 'application/json'
    }

    for model_name in models_to_try:
        try:
            payload = {
                'model': model_name,
                'messages': [
                    {'role': 'system', 'content': system_prompt},
                    {'role': 'user', 'content': query_text}
                ],
                'max_tokens': 600,
                'temperature': 0.7
            }
            res = requests.post(url, headers=headers, json=payload, timeout=10)
            if res.status_code == 200:
                res_data = res.json()
                msg = res_data['choices'][0]['message'].get('content', '').strip()
                if msg:
                    return {
                        'message': msg,
                        'is_system_data': False,
                        'suggestions': suggestions
                    }
        except Exception:
            continue
            
    return None

