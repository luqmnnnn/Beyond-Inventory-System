from django import forms
from django.conf import settings
from django.core.exceptions import ValidationError
from django.contrib.auth.models import User
from .models import Product, Supplier, InventoryTransaction, ProductQRCode, Asset
import os


# ProductForm
class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ['name', 'sku', 'description', 'price', 'minimum_stock', 'supplier', 'image']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Product Name'}),
            'sku': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'SKU Code'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Product Description'}),
            'price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'placeholder': '0.00'}),
            'minimum_stock': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '10'}),
            'supplier': forms.Select(attrs={'class': 'form-control'}),
            'image': forms.ClearableFileInput(attrs={'class': 'form-control', 'accept': '.jpg,.jpeg,.png,.gif,.bmp,.webp'})
        }


# SupplierForm
class SupplierForm(forms.ModelForm):
    class Meta:
        model = Supplier
        fields = ['name', 'contact_email', 'contact_phone', 'address']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Supplier Name'}),
            'contact_email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'email@example.com'}),
            'contact_phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Phone Number'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Supplier Address'}),
        }


# InventoryTransactionForm
class InventoryTransactionForm(forms.ModelForm):
    qr_codes = forms.ModelMultipleChoiceField(
        queryset=ProductQRCode.objects.all(),
        widget=forms.CheckboxSelectMultiple,
        required=False,
        label="QR Codes"
    )
    assets = forms.ModelMultipleChoiceField(
        queryset=Asset.objects.none(),
        widget=forms.CheckboxSelectMultiple,
        required=False,
        label="Select Assets (for OUT)"
    )

    class Meta:
        model = InventoryTransaction
        fields = [
            'product', 'quantity', 'transaction_type', 'supplier', 'notes', 
            'delivery_place', 'from_location', 'to_location', 
            'delivery_status', 'delivered_by', 'deliverer_phone', 
            'delivery_picture', 'qr_codes', 'assets'
        ]
        widgets = {
            'product': forms.Select(attrs={'class': 'form-control'}),
            'quantity': forms.NumberInput(attrs={'class': 'form-control', 'min': '1'}),
            'transaction_type': forms.Select(attrs={'class': 'form-control'}),
            'supplier': forms.Select(attrs={'class': 'form-control'}),
            'notes': forms.Textarea(attrs={'class': 'form-control'}),
            'delivery_place': forms.TextInput(attrs={'class': 'form-control'}),
            'from_location': forms.TextInput(attrs={'class': 'form-control'}),
            'to_location': forms.TextInput(attrs={'class': 'form-control'}),
            'delivery_status': forms.Select(attrs={'class': 'form-control'}),
            'delivered_by': forms.TextInput(attrs={'class': 'form-control'}),
            'deliverer_phone': forms.TextInput(attrs={'class': 'form-control'}),
            'delivery_picture': forms.ClearableFileInput(attrs={'class': 'form-control', 'accept': '.jpg,.jpeg,.png,.gif,.bmp,.webp'})
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        # Dynamically limit selectable assets when editing/creating OUT
        product = self.initial.get('product') or (self.instance.product if self.instance and self.instance.pk else None)
        if product:
            self.fields['assets'].queryset = Asset.objects.filter(product=product, in_stock=True)
        else:
            self.fields['assets'].queryset = Asset.objects.filter(in_stock=True)

    def clean_quantity(self):
        quantity = self.cleaned_data.get('quantity')
        if quantity <= 0:
            raise ValidationError('Quantity must be greater than zero.')
        return quantity

    def clean_delivery_picture(self):
        delivery_picture = self.cleaned_data.get('delivery_picture')
        if delivery_picture:
            allowed_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp']
            file_extension = os.path.splitext(delivery_picture.name)[1].lower()
            if file_extension not in allowed_extensions:
                raise ValidationError(f'Invalid file type. Only image files ({", ".join(allowed_extensions)}) are allowed.')
            max_size = getattr(settings, 'MAX_DELIVERY_PICTURE_SIZE', 5 * 1024 * 1024)
            if delivery_picture.size > max_size:
                size_mb = max_size / (1024 * 1024)
                raise ValidationError(f'Image file size too large. Maximum size allowed is {size_mb:.0f}MB.')
        return delivery_picture

    def save(self, commit=True):
        transaction = super().save(commit=False)
        
        # Handle QR codes
        qr_codes = self.cleaned_data.get('qr_codes')
        if qr_codes:
            transaction.qr_codes.set(qr_codes)
        
        # Handle user association
        if self.user:
            transaction.created_by = self.user

        # Attach selected assets to the instance for model save logic (OUT only)
        selected_assets = self.cleaned_data.get('assets')
        if selected_assets:
            transaction._selected_assets = list(selected_assets)
            
        if commit:
            transaction.save()
        return transaction


# StaffRegistrationForm
class StaffRegistrationForm(forms.ModelForm):
    password1 = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Password'}))
    password2 = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Confirm Password'}))
    first_name = forms.CharField(max_length=30, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First Name'}))
    last_name = forms.CharField(max_length=30, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last Name'}))

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'username', 'email']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Username'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email Address'}),
        }

    def clean_password2(self):
        password1 = self.cleaned_data.get("password1")
        password2 = self.cleaned_data.get("password2")
        if password1 and password2 and password1 != password2:
            raise ValidationError("Passwords don't match.")
        return password2

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password1"])
        user.is_staff = True
        if commit:
            user.save()
        return user


# LoginForm (for handling login page errors)
class LoginForm(forms.Form):
    username = forms.CharField(max_length=150, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Username'}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Password'}))