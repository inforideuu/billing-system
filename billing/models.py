from decimal import Decimal
from django.db import models
from django.contrib.auth.models import User
from inventory.models import Product

class Customer(models.Model):
    business = models.ForeignKey('core.Business', on_delete=models.CASCADE, null=True, blank=True, related_name='customers')
    name = models.CharField(max_length=200)
    phone = models.CharField(max_length=20, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    address = models.TextField(blank=True, null=True, help_text="Customer / Buyer full address")
    gstin = models.CharField(max_length=15, blank=True, null=True, help_text="Customer GSTIN (for B2B)")
    city = models.CharField(max_length=100, blank=True, default='')
    pincode = models.CharField(max_length=10, blank=True, default='')
    state_code = models.CharField(max_length=5, blank=True, default='')

    class Meta:
        indexes = [
            models.Index(fields=['business', 'name'], name='idx_cust_biz_name'),
        ]

    def __str__(self):
        return self.name

class FestivalOffer(models.Model):
    DISCOUNT_TYPES = (
        ('PERCENTAGE', 'Percentage'),
        ('FIXED', 'Fixed Amount'),
    )
    
    business = models.ForeignKey('core.Business', on_delete=models.CASCADE, related_name='offers')
    name = models.CharField(max_length=200)
    discount_type = models.CharField(max_length=10, choices=DISCOUNT_TYPES, default='PERCENTAGE')
    discount_value = models.DecimalField(max_digits=10, decimal_places=2)
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()
    is_active = models.BooleanField(default=True)
    
    # Selection logic
    apply_to_all = models.BooleanField(default=True)
    products = models.ManyToManyField(Product, blank=True, related_name='offers')
    categories = models.ManyToManyField('inventory.Category', blank=True, related_name='offers')
    
    priority = models.IntegerField(default=0, help_text="Higher priority offers are applied first")

    def __str__(self):
        return self.name

class Invoice(models.Model):
    PAYMENT_METHODS = (
        ('CASH', 'Cash'),
        ('CARD', 'Card'),
        ('UPI', 'UPI'),
    )
    
    STATUS_CHOICES = (
        ('PAID', 'Paid'),
        ('PENDING', 'Pending'),
        ('CANCELLED', 'Cancelled'),
    )

    business = models.ForeignKey('core.Business', on_delete=models.CASCADE, null=True, blank=True, related_name='invoices')
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    customer = models.ForeignKey(Customer, on_delete=models.SET_NULL, null=True, blank=True)
    date = models.DateTimeField(auto_now_add=True)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    discount_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    applied_offer_name = models.CharField(max_length=200, blank=True, null=True)
    gst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    cgst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    sgst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    igst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    is_igst = models.BooleanField(default=False)
    language = models.CharField(max_length=5, choices=(('EN', 'English'), ('TA', 'Tamil')), default='EN')
    payment_method = models.CharField(max_length=10, choices=PAYMENT_METHODS, default='CASH')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PAID')
    EINVOICE_STATUS_CHOICES = (
        ('NONE', 'Not Generated'),
        ('GENERATED', 'Generated'),
        ('CANCELLED', 'Cancelled'),
    )
    irn = models.CharField(max_length=64, blank=True, default='')
    ack_no = models.CharField(max_length=30, blank=True, default='')
    ack_date = models.CharField(max_length=30, blank=True, default='')
    signed_qr_code = models.TextField(blank=True, default='')
    einvoice_status = models.CharField(max_length=15, choices=EINVOICE_STATUS_CHOICES, default='NONE')
    einvoice_cancel_reason = models.CharField(max_length=100, blank=True, default='')
    einvoice_cancelled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=['business', 'date'], name='idx_inv_biz_date'),
            models.Index(fields=['business', 'payment_method'], name='idx_inv_biz_pay'),
        ]

    def __str__(self):
        return f"INV-{self.id} - {self.total_amount}"

class InvoiceItem(models.Model):
    invoice = models.ForeignKey(Invoice, related_name='items', on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, blank=True)
    product_name = models.CharField(max_length=200, blank=True, default='')
    quantity = models.DecimalField(max_digits=12, decimal_places=3, default=Decimal('1.000'))
    unit = models.CharField(max_length=20, blank=True, default='')
    original_unit_price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2) # Final price after discount
    hsn_code = models.CharField(max_length=20, blank=True, null=True) # at time of sale
    gst_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0.00) # at time of sale
    total_price = models.DecimalField(max_digits=12, decimal_places=2) # quantity * unit_price
    cogs_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)

    @property
    def display_name(self):
        return self.product.name if self.product else (self.product_name or 'Deleted Item')

    def save(self, *args, **kwargs):
        if self.product and not self.product_name:
            self.product_name = self.product.name
        if self.product and not self.unit:
            self.unit = self.product.unit or 'pcs'
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.display_name} x {self.quantity}"


class StockFifoAllocation(models.Model):
    """Tracks exact FIFO purchase-batch cost consumed by each sold InvoiceItem."""
    invoice_item = models.ForeignKey(InvoiceItem, on_delete=models.CASCADE, related_name='fifo_allocations')
    purchase_item = models.ForeignKey('inventory.PurchaseItem', on_delete=models.SET_NULL, null=True, blank=True, related_name='fifo_allocations')
    quantity = models.DecimalField(max_digits=12, decimal_places=3, default=Decimal('0.000'))
    unit_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    total_cost = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)

    def __str__(self):
        return f"INVItem-{self.invoice_item_id}: {self.quantity} x {self.unit_cost}"

class Quotation(models.Model):
    STATUS_CHOICES = (
        ('ACTIVE', 'Active'),
        ('CONVERTED', 'Converted to Invoice'),
        ('EXPIRED', 'Expired'),
    )

    business = models.ForeignKey('core.Business', on_delete=models.CASCADE, null=True, blank=True, related_name='quotations')
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    customer = models.ForeignKey(Customer, on_delete=models.SET_NULL, null=True, blank=True)
    date = models.DateTimeField(auto_now_add=True)
    valid_until = models.DateField(null=True, blank=True)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    discount_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    applied_offer_name = models.CharField(max_length=200, blank=True, null=True)
    gst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    cgst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    sgst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    igst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    is_igst = models.BooleanField(default=False)
    language = models.CharField(max_length=5, choices=(('EN', 'English'), ('TA', 'Tamil')), default='EN')
    is_gst_quotation = models.BooleanField(default=True)
    notes = models.TextField(blank=True, null=True)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='ACTIVE')
    converted_invoice = models.ForeignKey(Invoice, on_delete=models.SET_NULL, null=True, blank=True, related_name='source_quotations')

    class Meta:
        indexes = [
            models.Index(fields=['business', 'date'], name='idx_qtn_biz_date'),
            models.Index(fields=['business', 'status'], name='idx_qtn_biz_status'),
        ]

    def __str__(self):
        return f"QTN-{self.id} - {self.total_amount}"

class QuotationItem(models.Model):
    quotation = models.ForeignKey(Quotation, related_name='items', on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, blank=True)
    product_name = models.CharField(max_length=200, blank=True, default='')
    quantity = models.DecimalField(max_digits=12, decimal_places=3, default=Decimal('1.000'))
    original_unit_price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    hsn_code = models.CharField(max_length=20, blank=True, null=True)
    gst_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0.00)
    total_price = models.DecimalField(max_digits=12, decimal_places=2)

    @property
    def display_name(self):
        return self.product.name if self.product else (self.product_name or 'Deleted Item')

    def save(self, *args, **kwargs):
        if self.product and not self.product_name:
            self.product_name = self.product.name
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.display_name} x {self.quantity}"


class CreditNote(models.Model):
    """Sales Return / Post-Sale Adjustment reducing Outward GST Liability."""
    business = models.ForeignKey('core.Business', on_delete=models.CASCADE, related_name='credit_notes')
    invoice = models.ForeignKey(Invoice, on_delete=models.SET_NULL, null=True, blank=True, related_name='credit_notes')
    customer = models.ForeignKey(Customer, on_delete=models.SET_NULL, null=True, blank=True)
    note_number = models.CharField(max_length=50, blank=True, default='')
    date = models.DateTimeField(auto_now_add=True)
    reason = models.CharField(max_length=255, blank=True, default='Sales Return / Discount Adjustment')
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    cgst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    sgst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    igst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    gst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    is_igst = models.BooleanField(default=False)
    restore_stock = models.BooleanField(default=True)
    status = models.CharField(max_length=15, choices=(('DRAFT', 'Draft'), ('ACTIVE', 'Issued'), ('CANCELLED', 'Cancelled')), default='DRAFT')

    def __str__(self):
        return f"CN-{self.id} ({self.note_number or 'Credit Note'})"


class CreditNoteItem(models.Model):
    credit_note = models.ForeignKey(CreditNote, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, blank=True)
    product_name = models.CharField(max_length=200, blank=True, default='')
    quantity = models.DecimalField(max_digits=12, decimal_places=3, default=Decimal('1.000'))
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    gst_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0.00)
    gst_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    total_price = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)

    @property
    def display_name(self):
        return self.product.name if self.product else (self.product_name or 'Deleted Item')

    def save(self, *args, **kwargs):
        if self.product and not self.product_name:
            self.product_name = self.product.name
        super().save(*args, **kwargs)
