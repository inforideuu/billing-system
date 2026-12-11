from decimal import Decimal
from django.db import models

class Category(models.Model):
    business = models.ForeignKey('core.Business', on_delete=models.CASCADE, null=True, blank=True, related_name='categories')
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name

class Product(models.Model):
    business = models.ForeignKey('core.Business', on_delete=models.CASCADE, null=True, blank=True, related_name='products')
    name = models.CharField(max_length=200)
    name_ta = models.CharField(max_length=200, blank=True, null=True, help_text="Optional Tamil name for product/service")
    sku = models.CharField(max_length=50)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True)
    hsn_code = models.CharField(max_length=20, blank=True, null=True, help_text="HSN/SAC Code for GST")
    price = models.DecimalField(max_digits=10, decimal_places=2)
    gst_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0.00, help_text="GST percentage (e.g., 18.00)")
    stock_quantity = models.DecimalField(max_digits=12, decimal_places=3, default=Decimal('0.000'))
    min_stock_level = models.DecimalField(max_digits=12, decimal_places=3, default=Decimal('5.000'))
    unit = models.CharField(max_length=20, default='pcs', help_text="Base/selling unit of measurement (e.g. pcs, kg, g, L, m)")
    purchase_unit = models.CharField(max_length=20, blank=True, default='', help_text="Optional bulk purchase unit (e.g. box, kg, carton)")
    conversion_factor = models.DecimalField(max_digits=12, decimal_places=3, default=Decimal('1.000'), help_text="Base selling units per 1 purchase unit (e.g. 1 box = 12 pcs)")
    image = models.ImageField(upload_to='products/', null=True, blank=True)
    ITEM_TYPE_CHOICES = [
        ('PRODUCT', 'Product'),
        ('SERVICE', 'Service'),
    ]
    item_type = models.CharField(max_length=10, choices=ITEM_TYPE_CHOICES, default='PRODUCT')

    class Meta:
        indexes = [
            models.Index(fields=['business', 'item_type'], name='idx_prod_biz_type'),
            models.Index(fields=['business', 'sku'], name='idx_prod_biz_sku'),
        ]
    
    def __str__(self):
        return self.name

    @property
    def effective_purchase_unit(self):
        return self.purchase_unit or self.unit

    @property
    def is_low_stock(self):
        if self.item_type == 'SERVICE':
            return False
        return self.stock_quantity <= self.min_stock_level

class Supplier(models.Model):
    business = models.ForeignKey('core.Business', on_delete=models.CASCADE, null=True, blank=True, related_name='suppliers')
    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=15, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    gstin = models.CharField(max_length=15, blank=True, null=True, help_text="Supplier GST Number")
    address = models.TextField(blank=True, null=True)
    
    def __str__(self):
        return self.name

class Purchase(models.Model):
    business = models.ForeignKey('core.Business', on_delete=models.CASCADE, null=True, blank=True, related_name='purchases')
    PAYMENT_CHOICES = [('CASH', 'Cash'), ('UPI', 'UPI / Card'), ('CREDIT', 'Credit')]
    supplier = models.ForeignKey(Supplier, on_delete=models.SET_NULL, null=True, blank=True)
    purchase_date = models.DateTimeField(auto_now_add=True)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    gst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    cgst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    sgst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    igst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    is_igst = models.BooleanField(default=False)
    payment_method = models.CharField(max_length=10, choices=PAYMENT_CHOICES, default='CASH')
    invoice_number = models.CharField(max_length=50, blank=True, null=True, help_text="Supplier Reference Invoice #")
    
    def __str__(self):
        return f"PUR-{self.id} - {self.supplier.name if self.supplier else 'Unknown'}"

class Batch(models.Model):
    business = models.ForeignKey('core.Business', on_delete=models.CASCADE, null=True, blank=True, related_name='batches')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='batches')
    batch_number = models.CharField(max_length=50)
    manufacture_date = models.DateField(null=True, blank=True)
    expiry_date = models.DateField(null=True, blank=True)
    stock_quantity = models.DecimalField(max_digits=12, decimal_places=3, default=Decimal('0.000'))
    initial_quantity = models.DecimalField(max_digits=12, decimal_places=3, default=Decimal('0.000'))
    selling_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=['business', 'product', 'expiry_date'], name='idx_batch_biz_prod_exp'),
        ]
    
    def __str__(self):
        return f"{self.product.name} (Batch: {self.batch_number}) - Stock: {self.stock_quantity}"

    @property
    def is_expired(self):
        from datetime import date
        return bool(self.expiry_date and self.expiry_date <= date.today())

class PurchaseItem(models.Model):
    purchase = models.ForeignKey(Purchase, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.DecimalField(max_digits=12, decimal_places=3, default=Decimal('1.000'))
    remaining_quantity = models.DecimalField(max_digits=12, decimal_places=3, default=Decimal('0.000'))
    unit_cost = models.DecimalField(max_digits=10, decimal_places=2)
    gst_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0.00)
    gst_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    batch = models.ForeignKey(Batch, on_delete=models.SET_NULL, null=True, blank=True, related_name='purchase_items')
    
    def save(self, *args, **kwargs):
        is_new = self.pk is None
        if is_new and Decimal(str(self.remaining_quantity or 0)) == 0:
            self.remaining_quantity = Decimal(str(self.quantity))
        super().save(*args, **kwargs)
        if is_new and self.product.item_type == 'PRODUCT':
            self.product.stock_quantity = Decimal(str(self.product.stock_quantity or 0)) + Decimal(str(self.quantity))
            self.product.save()
            # If batch is associated, let's sync batch stock!
            if self.batch:
                self.batch.stock_quantity = Decimal(str(self.batch.stock_quantity or 0)) + Decimal(str(self.quantity))
                self.batch.save()
            
    def __str__(self):
        return f"{self.product.name} x {self.quantity}"


class DebitNote(models.Model):
    """Purchase Return / Supplier Adjustment reducing Input Tax Credit (ITC)."""
    business = models.ForeignKey('core.Business', on_delete=models.CASCADE, related_name='debit_notes')
    purchase = models.ForeignKey(Purchase, on_delete=models.SET_NULL, null=True, blank=True, related_name='debit_notes')
    supplier = models.ForeignKey(Supplier, on_delete=models.SET_NULL, null=True, blank=True)
    note_number = models.CharField(max_length=50, blank=True, default='')
    date = models.DateTimeField(auto_now_add=True)
    reason = models.CharField(max_length=255, blank=True, default='Purchase Return / Rate Difference')
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    cgst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    sgst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    igst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    gst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    is_igst = models.BooleanField(default=False)
    deduct_stock = models.BooleanField(default=True)
    status = models.CharField(max_length=15, choices=(('DRAFT', 'Draft'), ('ACTIVE', 'Issued'), ('CANCELLED', 'Cancelled')), default='DRAFT')

    def __str__(self):
        return f"DN-{self.id} ({self.note_number or 'Debit Note'})"


class DebitNoteItem(models.Model):
    debit_note = models.ForeignKey(DebitNote, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, blank=True)
    product_name = models.CharField(max_length=200, blank=True, default='')
    quantity = models.DecimalField(max_digits=12, decimal_places=3, default=Decimal('1.000'))
    remaining_quantity = models.DecimalField(max_digits=12, decimal_places=3, default=Decimal('0.000'))
    unit_cost = models.DecimalField(max_digits=10, decimal_places=2)
    gst_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0.00)
    gst_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)

    @property
    def display_name(self):
        return self.product.name if self.product else (self.product_name or 'Deleted Item')

    def save(self, *args, **kwargs):
        if self.product and not self.product_name:
            self.product_name = self.product.name
        super().save(*args, **kwargs)
