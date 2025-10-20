from django.db import models
import uuid
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F
import os
import qrcode
from io import BytesIO
from django.core.files.base import ContentFile
from PIL import Image


class Product(models.Model):
    name = models.CharField(max_length=200)
    sku = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    current_stock = models.IntegerField(default=0)
    minimum_stock = models.IntegerField(default=10)
    supplier = models.ForeignKey('Supplier', on_delete=models.SET_NULL, null=True, blank=True)
    image = models.ImageField(upload_to='product_images/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    qr_code_image = models.ImageField(upload_to='qr_codes/', blank=True, null=True)

    def __str__(self):
        return f"{self.name} ({self.sku})"

    @property
    def is_low_stock(self):
        return self.current_stock <= self.minimum_stock

    def clean(self):
        super().clean()
        if self.current_stock < 0:
            raise ValidationError({'current_stock': 'Stock cannot be negative.'})
        if self.minimum_stock < 0:
            raise ValidationError({'minimum_stock': 'Minimum stock cannot be negative.'})
        if self.price < 0:
            raise ValidationError({'price': 'Price cannot be negative.'})

    def save(self, *args, **kwargs):
        # Generate QR code image when a product is created or updated
        if not self.qr_code_image:
            self.generate_qr_code()
        super(Product, self).save(*args, **kwargs)
    
    def delete(self, *args, **kwargs):
        # When a product is deleted, its related transactions should also be deleted,
        # but without triggering stock validation, as the product itself is being removed.
        for transaction in self.inventorytransaction_set.all():
            transaction.delete(disable_stock_update=True)
        super().delete(*args, **kwargs)

    def generate_qr_code(self):
        """Generates a QR code for the product and saves it as an image."""
        # Create QR code instance
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        
        # Add data to QR code (using SKU as the data)
        qr.add_data(self.sku)
        qr.make(fit=True)

        # Create an image of the QR code
        qr_image = qr.make_image(fill_color="black", back_color="white")
        
        # Convert to BytesIO
        qr_io = BytesIO()
        qr_image.save(qr_io, format='PNG')
        qr_io.seek(0)

        # Save the QR code image as a file
        qr_file = ContentFile(qr_io.read())
        self.qr_code_image.save(f'{self.sku}_qr_code.png', qr_file)

    class Meta:
        ordering = ['name']
        constraints = [
            models.CheckConstraint(check=models.Q(current_stock__gte=0), name='positive_current_stock'),
            models.CheckConstraint(check=models.Q(minimum_stock__gte=0), name='positive_minimum_stock'),
            models.CheckConstraint(check=models.Q(price__gte=0), name='positive_price'),
        ]


class ProductQRCode(models.Model):
    product = models.ForeignKey(Product, related_name='qr_codes', on_delete=models.CASCADE)
    qr_code = models.CharField(max_length=100, unique=True)  # QR code value
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.product.name} - {self.qr_code}"


def delivery_picture_upload_path(instance, filename):
    """Generate upload path for delivery picture files"""
    # Create directory structure: delivery_pictures/YYYY/MM/
    date = timezone.now()
    path = f'delivery_pictures/{date.year}/{date.month:02d}/'
    
    # Clean filename and add timestamp to prevent conflicts
    name, ext = os.path.splitext(filename)
    safe_filename = f'{name}_{int(date.timestamp())}{ext}'
    
    return os.path.join(path, safe_filename)


class Supplier(models.Model):
    name = models.CharField(max_length=200)
    contact_email = models.EmailField(blank=True)
    contact_phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name
    
    def delete(self, *args, **kwargs):
        # When a supplier is deleted, its related transactions should also be deleted,
        # but without triggering stock validation, as the supplier itself is being removed.
        for transaction in self.inventorytransaction_set.all():
            transaction.delete(disable_stock_update=True)
        super().delete(*args, **kwargs)

    class Meta:
        ordering = ['name']


class AssetSerialCounter(models.Model):
    """Singleton counter to generate global sequential asset serial numbers."""
    last_value = models.BigIntegerField(default=0)

    @classmethod
    def next_values(cls, count: int):
        with transaction.atomic():
            # Ensure a single row exists
            counter, _ = cls.objects.select_for_update().get_or_create(pk=1, defaults={'last_value': 0})
            start = counter.last_value + 1
            counter.last_value += count
            counter.save(update_fields=['last_value'])
            return list(range(start, start + count))


class Asset(models.Model):
    """Represents a single physical unit of a product that can be tracked."""
    product = models.ForeignKey('Product', on_delete=models.CASCADE, related_name='assets')
    serial_number = models.BigIntegerField(unique=True)
    asset_id = models.CharField(max_length=64, unique=True)
    in_stock = models.BooleanField(default=True)
    current_location = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by_transaction = models.ForeignKey('InventoryTransaction', null=True, blank=True, on_delete=models.SET_NULL, related_name='created_assets')

    def __str__(self):
        return f"{self.asset_id} - {self.product.name}"

    @property
    def formatted_serial(self) -> str:
        return f"SMP{int(self.serial_number):05d}"

    @property
    def formatted_asset_id(self) -> str:
        return f"BYD-{int(self.serial_number):05d}"

    class Meta:
        indexes = [
            models.Index(fields=['product', 'in_stock']),
        ]


class AssetMovement(models.Model):
    """History of where an asset moved from and to, tied to a transaction."""
    asset = models.ForeignKey('Asset', on_delete=models.CASCADE, related_name='movements')
    transaction = models.ForeignKey('InventoryTransaction', on_delete=models.SET_NULL, null=True, blank=True, related_name='asset_movements')
    from_location = models.CharField(max_length=300, blank=True)
    to_location = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.asset.asset_id}: {self.from_location} -> {self.to_location}"


class InventoryTransaction(models.Model):
    TRANSACTION_TYPES = [
        ('IN', 'Stock In'),
        ('OUT', 'Stock Out'),
    ]

    DELIVERY_STATUS_CHOICES = [
        ('pending', 'Being Delivered'),
        ('delivered', 'Delivered'),
        ('failed', 'Failed'),
    ]
    
    # Add the transaction_id field
    transaction_id = models.CharField(max_length=255, unique=True, blank=True, editable=False)
    qr_codes = models.ManyToManyField(ProductQRCode, related_name='transactions', blank=True)
    product = models.ForeignKey('Product', on_delete=models.CASCADE)
    supplier = models.ForeignKey('Supplier', on_delete=models.CASCADE)
    transaction_type = models.CharField(max_length=3, choices=TRANSACTION_TYPES)
    quantity = models.IntegerField()
    notes = models.TextField()

    # Delivery tracking fields
    delivery_place = models.CharField(max_length=500, help_text="Delivery location/address")
    from_location = models.CharField(max_length=300, help_text="Origin/pickup location")
    to_location = models.CharField(max_length=300, help_text="Destination/delivery location")
    delivery_status = models.CharField(max_length=20, choices=DELIVERY_STATUS_CHOICES, help_text="Current delivery status")
    delivered_by = models.CharField(max_length=200, help_text="Name of delivery person")
    deliverer_phone = models.CharField(max_length=20, default="000-000-0000", help_text="Phone number of delivery person")
    delivery_picture = models.ImageField(upload_to='transaction_images/', blank=True, null=True, help_text="Upload photo of delivery/proof of delivery (optional)")
    
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey('auth.User', on_delete=models.SET_NULL, null=True, blank=True)

    _original_quantity = None
    _original_transaction_type = None
    _original_product_id = None

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._original_quantity = self.quantity
        self._original_transaction_type = self.transaction_type
        self._original_product_id = self.product_id

    def __str__(self):
        return f"{self.get_transaction_type_display()} - {self.product.name} ({self.quantity})"

    def clean(self):
        super().clean()
        if self.quantity <= 0:
            raise ValidationError({'quantity': 'Quantity must be greater than 0.'})

    @property
    def total_value(self):
        """Calculate the total value of this transaction"""
        return self.product.price * self.quantity

    @property
    def formatted_transaction_id(self):
        """Return the transaction ID in a simplified format."""
        # Ensure the transaction_id is generated
        if self.transaction_id:
            # Return 'BEYOND-' followed by the last 6 characters of the UUID transaction_id
            return f"BEYOND-{self.transaction_id[-6:]}"
        return "BEYOND-000000"  # Default in case transaction_id is not set
    
    @transaction.atomic
    def save(self, *args, **kwargs):
        # Generate transaction_id if it's new
        if not self.transaction_id:
            self.transaction_id = str(uuid.uuid4())  # Generate a unique transaction ID
            
        # Validate basic constraints first
        self.clean()

        is_new = self.pk is None
        product_changed = not is_new and self._original_product_id != self.product_id

        # Calculate the stock impact for the current product
        current_impact = self.quantity if self.transaction_type == 'IN' else -self.quantity

        # Handle product changes by updating both old and new products
        if product_changed:
            old_product = Product.objects.select_for_update().get(pk=self._original_product_id)
            new_product = Product.objects.select_for_update().get(pk=self.product_id)

            original_impact = self._original_quantity if self._original_transaction_type == 'IN' else -self._original_quantity
            old_product.current_stock = F('current_stock') - original_impact
            old_product.refresh_from_db()
            final_old_stock = old_product.current_stock - original_impact
            if final_old_stock < 0:
                raise ValidationError({'product': f'Cannot move transaction: would leave {old_product.name} with negative stock ({final_old_stock}).'})

            if self.transaction_type == 'OUT':
                new_product.refresh_from_db()
                if new_product.current_stock < self.quantity:
                    raise ValidationError({'quantity': f'Cannot move {self.quantity} items to {new_product.name}. Only {new_product.current_stock} available in stock.'})

            old_product_update = Product.objects.filter(pk=self._original_product_id, current_stock__gte=original_impact if original_impact > 0 else 0).update(current_stock=F('current_stock') - original_impact)
            if old_product_update != 1:
                raise ValidationError({'product': f'Failed to update {old_product.name}: insufficient stock for the operation.'})

            new_product_update = Product.objects.filter(pk=self.product_id, current_stock__gte=abs(current_impact) if current_impact < 0 else 0).update(current_stock=F('current_stock') + current_impact)
            if new_product_update != 1:
                raise ValidationError({'quantity': f'Failed to update {new_product.name}: insufficient stock for the operation.'})

        else:
            net_delta = current_impact
            if not is_new:
                original_impact = self._original_quantity if self._original_transaction_type == 'IN' else -self._original_quantity
                net_delta = current_impact - original_impact

            if net_delta < 0:
                product = Product.objects.select_for_update().get(pk=self.product_id)
                if product.current_stock < abs(net_delta):
                    available_after_reversal = product.current_stock
                    if not is_new:
                        original_impact = self._original_quantity if self._original_transaction_type == 'IN' else -self._original_quantity
                        available_after_reversal -= original_impact

                    raise ValidationError({'quantity': f'Cannot remove {abs(net_delta)} items. Only {available_after_reversal} would be available after this change.'})

            if net_delta != 0:
                affected_rows = Product.objects.filter(pk=self.product_id, current_stock__gte=abs(net_delta) if net_delta < 0 else 0).update(current_stock=F('current_stock') + net_delta)
                if affected_rows != 1:
                    raise ValidationError({'quantity': 'Failed to update stock: insufficient inventory for the operation.'})

        super().save(*args, **kwargs)

        # Update the original values for future edits
        self._original_quantity = self.quantity
        self._original_transaction_type = self.transaction_type
        self._original_product_id = self.product_id

        # Asset handling
        if is_new:
            if self.transaction_type == 'IN':
                # Create per-unit assets and initial movement into inventory/to_location
                now_location = self.to_location if hasattr(self, 'to_location') else ''
                serials = AssetSerialCounter.next_values(self.quantity)
                assets_to_create = []
                for serial in serials:
                    assets_to_create.append(
                        Asset(
                            product=self.product,
                            serial_number=serial,
                            asset_id=f"BYD-{serial:05d}",
                            in_stock=True,
                            current_location=now_location,
                            created_by_transaction=self,
                        )
                    )
                created_assets = Asset.objects.bulk_create(assets_to_create)
                # Log movements
                AssetMovement.objects.bulk_create([
                    AssetMovement(
                        asset=a,
                        transaction=self,
                        from_location='',
                        to_location=now_location,
                    ) for a in created_assets
                ])
            elif self.transaction_type == 'OUT':
                # Allocate assets from form selection if provided; else FIFO
                selected_assets = getattr(self, '_selected_assets', None)
                if selected_assets is not None and len(selected_assets) == 0:
                    selected_assets = None
                if selected_assets is not None:
                    available_assets = list(Asset.objects.select_for_update().filter(id__in=[a.id for a in selected_assets], product=self.product, in_stock=True))
                    if len(available_assets) != self.quantity:
                        raise ValidationError({'assets': f'Selected assets count must equal quantity {self.quantity} and be available.'})
                else:
                    available_assets = list(
                        Asset.objects.select_for_update()
                        .filter(product=self.product, in_stock=True)
                        .order_by('created_at')[: self.quantity]
                    )
                    # If we don't have enough asset records in stock but product.current_stock suggests we do,
                    # backfill missing asset records to align with counted stock (legacy data support)
                    if len(available_assets) < self.quantity:
                        in_stock_asset_count = Asset.objects.filter(product=self.product, in_stock=True).count()
                        missing_pool = max(0, self.product.current_stock - in_stock_asset_count)
                        needed = self.quantity - len(available_assets)
                        to_create = min(missing_pool, needed)
                        if to_create > 0:
                            serials = AssetSerialCounter.next_values(to_create)
                            backfill_assets = []
                            from_loc = self.from_location if hasattr(self, 'from_location') else ''
                            for serial in serials:
                                backfill_assets.append(Asset(
                                    product=self.product,
                                    serial_number=serial,
                                    asset_id=f"BYD-{serial:05d}",
                                    in_stock=True,
                                    current_location=from_loc,
                                ))
                            Asset.objects.bulk_create(backfill_assets)
                            # Re-fetch FIFO including backfilled ones
                            available_assets = list(
                                Asset.objects.select_for_update()
                                .filter(product=self.product, in_stock=True)
                                .order_by('created_at')[: self.quantity]
                            )
                    if len(available_assets) < self.quantity:
                        raise ValidationError({'quantity': f'Not enough assets available to fulfill OUT: need {self.quantity}, have {len(available_assets)}'})
                destination = self.to_location
                movements = []
                for asset in available_assets:
                    from_loc = asset.current_location
                    asset.in_stock = False
                    asset.current_location = destination
                    movements.append(AssetMovement(asset=asset, transaction=self, from_location=from_loc, to_location=destination))
                Asset.objects.bulk_update(available_assets, ['in_stock', 'current_location'])
                AssetMovement.objects.bulk_create(movements)
        else:
            # Handle edits for OUT transactions: revert previous allocations and apply new selection
            if self.transaction_type == 'OUT':
                # Revert previously allocated assets for this transaction
                prev_movements = list(AssetMovement.objects.select_related('asset').filter(transaction=self))
                if prev_movements:
                    assets_to_revert = []
                    for mv in prev_movements:
                        asset = mv.asset
                        asset.in_stock = True
                        asset.current_location = mv.from_location
                        assets_to_revert.append(asset)
                    Asset.objects.bulk_update(assets_to_revert, ['in_stock', 'current_location'])
                    AssetMovement.objects.filter(transaction=self).delete()
 
                # Apply new selection
                selected_assets = getattr(self, '_selected_assets', None)
                if selected_assets is not None and len(selected_assets) == 0:
                    selected_assets = None
                if selected_assets is None:
                    # If no explicit selection provided on edit, reassign FIFO
                    available_assets = list(
                        Asset.objects.select_for_update()
                        .filter(product=self.product, in_stock=True)
                        .order_by('created_at')[: self.quantity]
                    )
                    if len(available_assets) < self.quantity:
                        in_stock_asset_count = Asset.objects.filter(product=self.product, in_stock=True).count()
                        missing_pool = max(0, self.product.current_stock - in_stock_asset_count)
                        needed = self.quantity - len(available_assets)
                        to_create = min(missing_pool, needed)
                        if to_create > 0:
                            serials = AssetSerialCounter.next_values(to_create)
                            backfill_assets = []
                            from_loc = self.from_location if hasattr(self, 'from_location') else ''
                            for serial in serials:
                                backfill_assets.append(Asset(
                                    product=self.product,
                                    serial_number=serial,
                                    asset_id=f"BYD-{serial:05d}",
                                    in_stock=True,
                                    current_location=from_loc,
                                ))
                            Asset.objects.bulk_create(backfill_assets)
                            available_assets = list(
                                Asset.objects.select_for_update()
                                .filter(product=self.product, in_stock=True)
                                .order_by('created_at')[: self.quantity]
                            )
                    if len(available_assets) < self.quantity:
                        raise ValidationError({'quantity': f'Not enough assets available to fulfill OUT: need {self.quantity}, have {len(available_assets)}'})
                else:
                    available_assets = list(Asset.objects.select_for_update().filter(id__in=[a.id for a in selected_assets], product=self.product, in_stock=True))
                    if len(available_assets) != self.quantity:
                        raise ValidationError({'assets': f'Selected assets count must equal quantity {self.quantity} and be available.'})
                destination = self.to_location
                movements = []
                for asset in available_assets:
                    from_loc = asset.current_location
                    asset.in_stock = False
                    asset.current_location = destination
                    movements.append(AssetMovement(asset=asset, transaction=self, from_location=from_loc, to_location=destination))
                Asset.objects.bulk_update(available_assets, ['in_stock', 'current_location'])
                AssetMovement.objects.bulk_create(movements)

    @transaction.atomic
    def delete(self, *args, **kwargs):
        disable_stock_update = kwargs.pop('disable_stock_update', False)

        # Adjust assets for transaction deletions
        if self.transaction_type == 'OUT':
            # Return assets back to stock and remove movements
            prev_movements = list(AssetMovement.objects.select_related('asset').filter(transaction=self))
            if prev_movements:
                assets_to_revert = []
                for mv in prev_movements:
                    asset = mv.asset
                    asset.in_stock = True
                    asset.current_location = mv.from_location
                    assets_to_revert.append(asset)
                Asset.objects.bulk_update(assets_to_revert, ['in_stock', 'current_location'])
                AssetMovement.objects.filter(transaction=self).delete()
        elif self.transaction_type == 'IN':
            # Delete assets created by this transaction if they are still in stock
            created_assets_qs = Asset.objects.filter(created_by_transaction=self)
            not_in_stock_count = created_assets_qs.filter(in_stock=False).count()
            if not_in_stock_count > 0:
                raise ValidationError({'delete': 'Cannot delete IN transaction: some created assets have been moved out.'})
            created_assets_qs.delete()

        if not disable_stock_update:
            reverse_impact = -self.quantity if self.transaction_type == 'IN' else self.quantity

            if reverse_impact < 0:
                product = Product.objects.select_for_update().get(pk=self.product_id)
                if product.current_stock < abs(reverse_impact):
                    raise ValidationError({'delete': f'Cannot delete transaction: would leave {product.name} with negative stock. Current: {product.current_stock}, trying to remove: {abs(reverse_impact)}'})

            affected_rows = Product.objects.filter(pk=self.product_id, current_stock__gte=abs(reverse_impact) if reverse_impact < 0 else 0).update(current_stock=F('current_stock') + reverse_impact)
            if affected_rows != 1:
                raise ValidationError({'delete': 'Failed to delete transaction: insufficient stock to reverse the transaction.'})

        super().delete(*args, **kwargs)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.CheckConstraint(check=models.Q(quantity__gt=0), name='positive_quantity'),
        ]


class TransactionQRCode(models.Model):
    transaction = models.ForeignKey(InventoryTransaction, related_name='transaction_qr_codes', on_delete=models.CASCADE)
    qr_code = models.ForeignKey(ProductQRCode, related_name='transaction_qr_codes', on_delete=models.CASCADE)
    
    def __str__(self):
        return f"QR Code {self.qr_code.qr_code} for {self.transaction.transaction_id}"