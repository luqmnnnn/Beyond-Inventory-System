from django.contrib import admin
from django.contrib import messages
from django.core.exceptions import ValidationError
from .models import Product, Supplier, InventoryTransaction


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ['name', 'contact_email', 'contact_phone', 'created_at']
    search_fields = ['name', 'contact_email']
    list_filter = ['created_at']


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'sku', 'price', 'current_stock', 'minimum_stock', 'is_low_stock', 'supplier']
    list_filter = ['supplier', 'created_at']
    search_fields = ['name', 'sku', 'description']
    list_editable = ['minimum_stock']  # Removed current_stock from editable fields
    readonly_fields = ['created_at', 'updated_at', 'current_stock']  # Made current_stock read-only
    
    def is_low_stock(self, obj):
        return obj.is_low_stock
    is_low_stock.boolean = True
    is_low_stock.short_description = 'Low Stock'
    
    def get_readonly_fields(self, request, obj=None):
        readonly_fields = list(super().get_readonly_fields(request, obj))
        # Always make current_stock read-only to prevent direct manipulation
        if 'current_stock' not in readonly_fields:
            readonly_fields.append('current_stock')
        return readonly_fields

@admin.register(InventoryTransaction)
class InventoryTransactionAdmin(admin.ModelAdmin):
    list_display = ['transaction_id', 'product', 'transaction_type', 'quantity', 'created_at', 'created_by']
    list_filter = ['transaction_type', 'created_at']
    search_fields = ['product__name', 'product__sku', 'notes']
    readonly_fields = ['created_at', 'transaction_id']  # Ensure it's readonly

    def save_model(self, request, obj, form, change):
        if not obj.created_by:
            obj.created_by = request.user
        try:
            super().save_model(request, obj, form, change)
            if change:
                messages.success(request, f'Inventory transaction updated successfully. Product stock adjusted accordingly.')
            else:
                messages.success(request, f'Inventory transaction created successfully. Product stock updated to {obj.product.current_stock}.')
        except ValidationError as e:
            # Add validation error messages to the admin interface
            for field, errors in e.message_dict.items():
                for error in errors:
                    messages.error(request, f'{field.title()}: {error}')
            raise

    def delete_model(self, request, obj):
        product_name = obj.product.name
        try:
            super().delete_model(request, obj)
            messages.success(request, f'Inventory transaction deleted successfully. Stock for {product_name} has been adjusted accordingly.')
        except Exception as e:
            messages.error(request, f'Error deleting transaction: {str(e)}')
            raise

    def delete_queryset(self, request, queryset):
        try:
            count = queryset.count()
            # Delete each transaction individually to ensure stock reconciliation
            # We can't use bulk delete because it bypasses the delete() method
            for transaction in queryset:
                transaction.delete()
            messages.success(request, f'{count} inventory transactions deleted successfully. Product stocks have been adjusted accordingly.')
        except Exception as e:
            messages.error(request, f'Error deleting transactions: {str(e)}')
            raise

    list_display = ['product', 'transaction_type', 'quantity', 'created_at', 'created_by']
    list_filter = ['transaction_type', 'created_at']
    search_fields = ['product__name', 'product__sku', 'notes']
    readonly_fields = ['created_at']
    
    def save_model(self, request, obj, form, change):
        if not obj.created_by:
            obj.created_by = request.user
        try:
            super().save_model(request, obj, form, change)
            if change:
                messages.success(request, f'Inventory transaction updated successfully. Product stock adjusted accordingly.')
            else:
                messages.success(request, f'Inventory transaction created successfully. Product stock updated to {obj.product.current_stock}.')
        except ValidationError as e:
            # Add validation error messages to the admin interface
            for field, errors in e.message_dict.items():
                for error in errors:
                    messages.error(request, f'{field.title()}: {error}')
            raise
    
    def delete_model(self, request, obj):
        product_name = obj.product.name
        try:
            super().delete_model(request, obj)
            messages.success(request, f'Inventory transaction deleted successfully. Stock for {product_name} has been adjusted accordingly.')
        except Exception as e:
            messages.error(request, f'Error deleting transaction: {str(e)}')
            raise
    
    def delete_queryset(self, request, queryset):
        try:
            count = queryset.count()
            # Delete each transaction individually to ensure stock reconciliation
            # We can't use bulk delete because it bypasses the delete() method
            for transaction in queryset:
                transaction.delete()
            messages.success(request, f'{count} inventory transactions deleted successfully. Product stocks have been adjusted accordingly.')
        except Exception as e:
            messages.error(request, f'Error deleting transactions: {str(e)}')
            raise
