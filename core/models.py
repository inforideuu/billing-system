from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver

class Plan(models.Model):
    name = models.CharField(max_length=100, unique=True)
    price_3_months = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    price_6_months = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    price_year = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    max_cashiers = models.IntegerField(default=2, help_text="Maximum allowed cashiers (-1 for unlimited)")
    max_branches = models.IntegerField(default=0, help_text="Maximum allowed sub-branches (0 for none, -1 for unlimited)")
    description = models.TextField(blank=True, null=True)
    
    # Feature toggles
    has_festival_offers = models.BooleanField(default=False)
    has_batch_tracking = models.BooleanField(default=False)
    has_smart_insights = models.BooleanField(default=False)
    has_forecasting = models.BooleanField(default=False)
    has_dynamic_pricing = models.BooleanField(default=False)
    has_advanced_reports = models.BooleanField(default=False)
    has_multi_branch = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} (3m: Rs. {self.price_3_months}, 6m: Rs. {self.price_6_months}, 12m: Rs. {self.price_year})"

class Business(models.Model):
    name = models.CharField(max_length=200)
    owner_name = models.CharField(max_length=200, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    gstin = models.CharField(max_length=15, blank=True, null=True, help_text="GST Identification Number")
    city = models.CharField(max_length=100, blank=True, default='')
    pincode = models.CharField(max_length=10, blank=True, default='')
    state_code = models.CharField(max_length=5, blank=True, default='', help_text="2-digit GST State Code (e.g. 33)")
    logo = models.ImageField(upload_to='business_logos/', null=True, blank=True)
    parent_business = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='sub_branches', help_text="Head branch if this business is a sub-branch")
    subscription_plan = models.ForeignKey(Plan, on_delete=models.SET_NULL, null=True, blank=True, related_name='businesses')
    is_subscription_active = models.BooleanField(default=True)
    subscription_end_date = models.DateTimeField(null=True, blank=True)
    festival_offer_enabled = models.BooleanField(default=False, help_text="Global toggle for Festival Offers")
    gst_enabled = models.BooleanField(default=True, help_text="Toggle GST billing on/off for the business")
    einvoice_enabled = models.BooleanField(default=False, help_text="Enable B2B E-Invoice (NIC JSON & IRN/QR) for this business")
    sandbox_api_env = models.CharField(max_length=10, choices=[('TEST', 'Test (Sandbox)'), ('LIVE', 'Production (Live)')], default='TEST')
    sandbox_api_key = models.CharField(max_length=120, blank=True, default='')
    sandbox_api_secret = models.CharField(max_length=120, blank=True, default='')
    sandbox_access_token = models.TextField(blank=True, default='')
    sandbox_token_expires_at = models.DateTimeField(null=True, blank=True)
    
    # Advanced Intelligent Features Configuration
    smart_insights_enabled = models.BooleanField(default=True, help_text="Toggle Smart Insights module")
    forecasting_enabled = models.BooleanField(default=True, help_text="Toggle Demand Forecasting module")
    dynamic_pricing_enabled = models.BooleanField(default=False, help_text="Toggle Dynamic Pricing system")
    batch_tracking_enabled = models.BooleanField(default=True, help_text="Toggle Batch & Expiry tracking module")
    
    # Alert and Pricing Thresholds
    low_stock_alerts_enabled = models.BooleanField(default=True, help_text="Enable low stock alerts based on per-product threshold")
    low_stock_threshold = models.IntegerField(default=5, help_text="Minimum stock level for alerts")
    expiry_alert_days = models.IntegerField(default=30, help_text="Days prior to expiry for warning alerts")
    
    # Dynamic Pricing Adjustment percentages
    pricing_low_stock_percent = models.DecimalField(max_digits=5, decimal_places=2, default=10.00, help_text="Percent price increase for low stock")
    pricing_high_demand_percent = models.DecimalField(max_digits=5, decimal_places=2, default=15.00, help_text="Percent price increase for high demand")
    pricing_clearance_percent = models.DecimalField(max_digits=5, decimal_places=2, default=20.00, help_text="Percent price discount for near-expiry clearance")
    
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    @property
    def is_sub_branch(self):
        return self.parent_business_id is not None

    @property
    def root_business(self):
        return self.parent_business if self.parent_business_id else self

    @property
    def effective_plan(self):
        return self.root_business.subscription_plan

    @property
    def effective_subscription_active(self):
        return self.root_business.is_subscription_active

    @property
    def effective_subscription_end_date(self):
        return self.root_business.subscription_end_date

    @property
    def is_on_trial(self):
        """Return True when active with a plan but no successful paid subscription payment yet."""
        if not self.is_subscription_active or not self.subscription_plan:
            return False
        return not self.payments.filter(status='SUCCESS').exists()

    @property
    def logo_src(self):
        """Return inline base64 data URI for the uploaded logo (fallback to .url) so it renders reliably everywhere."""
        if not self.logo:
            return ''
        try:
            import base64
            import mimetypes
            import os
            path = self.logo.path
            if os.path.exists(path) and os.path.getsize(path) <= 2 * 1024 * 1024:
                mime, _ = mimetypes.guess_type(path)
                if not mime:
                    mime = 'image/png'
                with open(path, 'rb') as f:
                    encoded = base64.b64encode(f.read()).decode('ascii')
                return f"data:{mime};base64,{encoded}"
        except Exception:
            pass
        try:
            return self.logo.url
        except Exception:
            return ''

    class Meta:
        verbose_name_plural = "Businesses"

class UserProfile(models.Model):
    ROLE_CHOICES = [
        ('SUPER_ADMIN', 'Super Admin'),
        ('ADMIN', 'Admin (Shop Owner)'),
        ('CASHIER', 'Cashier'),
    ]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='CASHIER')
    business = models.ForeignKey(Business, on_delete=models.CASCADE, null=True, blank=True, related_name='users')
    
    # Password recovery & security question configurations
    security_question = models.CharField(max_length=255, blank=True, null=True, help_text="Preconfigured security question")
    security_answer = models.CharField(max_length=255, blank=True, null=True, help_text="Preconfigured security answer")
    reset_code = models.CharField(max_length=6, blank=True, null=True, help_text="Temporary 6-digit recovery code")
    reset_code_created_at = models.DateTimeField(blank=True, null=True, help_text="Timestamp when reset code was issued")
    
    def __str__(self):
        return f"{self.user.username} - {self.get_role_display()}"

@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        default_role = 'SUPER_ADMIN' if instance.is_superuser else 'CASHIER'
        UserProfile.objects.get_or_create(user=instance, defaults={'role': default_role})

@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    if not hasattr(instance, 'profile'):
        default_role = 'SUPER_ADMIN' if instance.is_superuser else 'CASHIER'
        UserProfile.objects.get_or_create(user=instance, defaults={'role': default_role})
    else:
        instance.profile.save()

class SubscriptionPayment(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('SUCCESS', 'Success'),
        ('FAILED', 'Failed'),
    ]
    business = models.ForeignKey(Business, on_delete=models.SET_NULL, null=True, blank=True, related_name='payments')
    business_name_snapshot = models.CharField(max_length=200, blank=True, default='')
    plan = models.ForeignKey(Plan, on_delete=models.SET_NULL, null=True)
    razorpay_order_id = models.CharField(max_length=100, unique=True)
    razorpay_payment_id = models.CharField(max_length=100, blank=True, null=True)
    razorpay_signature = models.CharField(max_length=200, blank=True, null=True)
    upi_utr_number = models.CharField(max_length=50, blank=True, null=True)
    payment_screenshot = models.ImageField(upload_to='payment_screenshots/', blank=True, null=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    original_amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    coupon = models.ForeignKey('SubscriptionCoupon', on_delete=models.SET_NULL, null=True, blank=True, related_name='payments')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    duration_months = models.IntegerField(default=3, help_text="Duration purchased in months")
    paid_at = models.DateTimeField(null=True, blank=True)
    validity_end_date = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if self.business and not self.business_name_snapshot:
            self.business_name_snapshot = self.business.name
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Payment {self.razorpay_order_id} - {self.status} (Rs. {self.amount} for {self.duration_months}m)"

    @property
    def screenshot_src(self):
        """Return inline base64 data URI for the payment screenshot (fallback to .url)."""
        if not self.payment_screenshot:
            return ''
        try:
            import base64
            import mimetypes
            import os
            path = self.payment_screenshot.path
            if os.path.exists(path) and os.path.getsize(path) <= 2 * 1024 * 1024:
                mime, _ = mimetypes.guess_type(path)
                if not mime:
                    mime = 'image/png'
                with open(path, 'rb') as f:
                    encoded = base64.b64encode(f.read()).decode('ascii')
                return f"data:{mime};base64,{encoded}"
        except Exception:
            pass
        try:
            return self.payment_screenshot.url
        except Exception:
            return ''


class DemoRequest(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('DECLINED', 'Declined'),
    ]
    business_name = models.CharField(max_length=200)
    owner_name = models.CharField(max_length=200)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    username = models.CharField(max_length=150)
    password = models.CharField(max_length=128)  # Store hashed password
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Demo Request: {self.business_name} ({self.status})"


class PlatformSettings(models.Model):
    demo_trial_days = models.PositiveIntegerField(default=3, help_text="Default trial validity days for approved demo businesses")
    sandbox_api_env = models.CharField(max_length=10, choices=[('TEST', 'Test (Sandbox)'), ('LIVE', 'Production (Live)')], default='TEST')
    sandbox_api_key = models.CharField(max_length=120, blank=True, default='')
    sandbox_api_secret = models.CharField(max_length=120, blank=True, default='')
    updated_at = models.DateTimeField(auto_now=True)

    @classmethod
    def get_solo(cls):
        obj = cls.objects.first()
        if obj is None:
            obj = cls.objects.create(demo_trial_days=3)
        return obj

    def __str__(self):
        return f"Platform Settings (Demo Trial: {self.demo_trial_days} days)"


class DeletedBusinessArchive(models.Model):
    """Preserves lifetime platform billing totals when a Business and its invoices are deleted."""
    business_name = models.CharField(max_length=200)
    invoices_count = models.IntegerField(default=0)
    billing_total = models.DecimalField(max_digits=14, decimal_places=2, default=0.00)
    deleted_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.business_name} ({self.invoices_count} bills, Rs. {self.billing_total})"


class SubscriptionCoupon(models.Model):
    """Super Admin managed coupon codes for store admin subscription upgrades."""
    DISCOUNT_TYPE_CHOICES = [
        ('PERCENTAGE', 'Percentage (%)'),
        ('FIXED', 'Fixed Amount (₹)'),
    ]
    AVAILABILITY_CHOICES = [
        ('AVAILABLE', 'Available (All Store Admins)'),
        ('UNAVAILABLE', 'Unavailable (Other Software)'),
    ]

    code = models.CharField(max_length=50, unique=True)
    discount_type = models.CharField(max_length=20, choices=DISCOUNT_TYPE_CHOICES, default='PERCENTAGE')
    discount_value = models.DecimalField(max_digits=10, decimal_places=2)
    availability = models.CharField(max_length=20, choices=AVAILABILITY_CHOICES, default='AVAILABLE')
    description = models.CharField(max_length=200, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        self.code = (self.code or '').strip().upper()
        super().save(*args, **kwargs)

    def calculate_discount(self, original_price):
        from decimal import Decimal
        price = Decimal(str(original_price))
        if price <= Decimal('0.00'):
            return Decimal('0.00'), Decimal('0.00')
        if self.discount_type == 'PERCENTAGE':
            discount = (price * self.discount_value / Decimal('100')).quantize(Decimal('0.01'))
        else:
            discount = Decimal(str(self.discount_value)).quantize(Decimal('0.01'))
        discount = max(Decimal('0.00'), min(discount, price))
        final_price = max(Decimal('0.00'), (price - discount).quantize(Decimal('0.01')))
        return discount, final_price

    def __str__(self):
        return f"{self.code} ({self.get_availability_display()})"


class CouponRedemption(models.Model):
    """Tracks one-time coupon usage per store admin business."""
    coupon = models.ForeignKey(SubscriptionCoupon, on_delete=models.CASCADE, related_name='redemptions')
    business = models.ForeignKey(Business, on_delete=models.CASCADE, related_name='coupon_redemptions')
    payment = models.ForeignKey(SubscriptionPayment, on_delete=models.SET_NULL, null=True, blank=True, related_name='coupon_redemptions')
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    redeemed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('coupon', 'business')

    def __str__(self):
        return f"{self.coupon.code} used by {self.business.name}"


