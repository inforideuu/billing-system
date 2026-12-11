from django.core.management.base import BaseCommand
from core.models import Plan, Business
from django.utils import timezone
from datetime import timedelta

class Command(BaseCommand):
    help = "Seeds or restores the default subscription plans (Basic, Standard, Premium)"

    def handle(self, *args, **options):
        plans_data = [
            {
                "name": "Basic",
                "price_3_months": 1199.00,
                "price_6_months": 2199.00,
                "price_year": 3999.00,
                "max_cashiers": 2,
                "description": "Essential features for small shops. Includes core billing, simple inventory, and basic dashboard analytics.",
                "has_festival_offers": False,
                "has_batch_tracking": False,
                "has_smart_insights": False,
                "has_forecasting": False,
                "has_dynamic_pricing": False,
                "has_advanced_reports": False
            },
            {
                "name": "Standard",
                "price_3_months": 2699.00,
                "price_6_months": 4999.00,
                "price_year": 8999.00,
                "max_cashiers": 10,
                "description": "Perfect for growing businesses. Adds supplier management, purchase orders, batch & expiry tracking, festival offers, and advanced reports.",
                "has_festival_offers": True,
                "has_batch_tracking": True,
                "has_smart_insights": False,
                "has_forecasting": False,
                "has_dynamic_pricing": False,
                "has_advanced_reports": True
            },
            {
                "name": "Premium",
                "price_3_months": 5399.00,
                "price_6_months": 9999.00,
                "price_year": 17999.00,
                "max_cashiers": -1,
                "description": "The complete intelligent store solution. Unlocks all features including Smart AI Insights, Demand Forecasting, Dynamic Auto-Pricing, and unlimited cashier accounts.",
                "has_festival_offers": True,
                "has_batch_tracking": True,
                "has_smart_insights": True,
                "has_forecasting": True,
                "has_dynamic_pricing": True,
                "has_advanced_reports": True
            }
        ]

        created_plans = {}
        for p_data in plans_data:
            plan, created = Plan.objects.update_or_create(
                name=p_data["name"],
                defaults=p_data
            )
            status = "Created" if created else "Updated"
            self.stdout.write(self.style.SUCCESS(f"[{status}] {plan.name} Plan: 3M=₹{plan.price_3_months}, 6M=₹{plan.price_6_months}, 1Y=₹{plan.price_year}"))
            created_plans[plan.name] = plan

        # Attach any active business without a plan to Premium
        for biz in Business.objects.filter(subscription_plan__isnull=True):
            biz.subscription_plan = created_plans["Premium"]
            biz.is_subscription_active = True
            biz.subscription_end_date = timezone.now() + timedelta(days=365)
            biz.save()
            self.stdout.write(self.style.SUCCESS(f"Assigned Premium plan to business '{biz.name}'"))

        self.stdout.write(self.style.SUCCESS("All subscription plans seeded successfully!"))
