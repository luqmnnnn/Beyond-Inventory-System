from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login
from django.contrib.auth.models import User
from django.db.models import Sum, Count, Q, F
from django.http import JsonResponse, HttpResponse, Http404
from django.conf import settings
import qrcode
import json
from datetime import datetime, timedelta
from django.utils import timezone
from django.db.models.functions import TruncDate
from .models import Product, Supplier, InventoryTransaction, Asset, AssetMovement
from .forms import ProductForm, SupplierForm, InventoryTransactionForm, StaffRegistrationForm, LoginForm


@login_required
def dashboard(request):
    """Main dashboard with inventory overview"""
    total_products = Product.objects.count()
    low_stock_products = Product.objects.filter(current_stock__lte=F('minimum_stock'))
    recent_transactions = InventoryTransaction.objects.select_related('product').order_by('-created_at')[:10]
    
    # Calculate total inventory value
    total_value = Product.objects.aggregate(
        total=Sum(F('current_stock') * F('price'))
    )['total'] or 0
    
    context = {
        'total_products': total_products,
        'low_stock_count': low_stock_products.count(),
        'low_stock_products': low_stock_products[:5],
        'recent_transactions': recent_transactions,
        'total_inventory_value': total_value,
    }
    return render(request, 'inventory/dashboard.html', context)


@login_required
def product_list(request):
    """List all products with search and filtering"""
    query = request.GET.get('search', '')
    supplier_filter = request.GET.get('supplier', '')
    asset_id_query = request.GET.get('asset_id', '')
    serial_query = request.GET.get('serial_number', '')
    
    products = Product.objects.select_related('supplier')
    
    if query:
        products = products.filter(
            Q(name__icontains=query) | 
            Q(sku__icontains=query) | 
            Q(description__icontains=query)
        )
    
    if supplier_filter:
        products = products.filter(supplier_id=supplier_filter)

    # Filter products by presence of assets matching asset_id or serial_number
    if asset_id_query:
        products = products.filter(assets__asset_id__icontains=asset_id_query)
    if serial_query:
        products = products.filter(assets__serial_number__iexact=serial_query)
    products = products.distinct()
    
    suppliers = Supplier.objects.all()
    
    context = {
        'products': products,
        'suppliers': suppliers,
        'search_query': query,
        'selected_supplier': supplier_filter,
        'asset_id_query': asset_id_query,
        'serial_query': serial_query,
    }
    return render(request, 'inventory/product_list.html', context)


def product_create(request):
    """Create a new product and generate QR code"""
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            # Save product first
            product = form.save()

            # Generate QR code for the product SKU
            product_sku = product.sku
            qr_code_image_path = f"{settings.MEDIA_ROOT}/qr_codes/{product_sku}"

            # Create QR code instance
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=10,
                border=4,
            )
            
            # Add data to QR code (using SKU as the data)
            qr.add_data(product_sku)
            qr.make(fit=True)

            # Create an image of the QR code
            qr_image = qr.make_image(fill_color="black", back_color="white")
            
            # Save QR code image
            qr_image.save(f"{qr_code_image_path}.png")

            # Save the correct QR code path in the product model
            product.qr_code_image = f"qr_codes/{product_sku}.png"
            product.save()

            messages.success(request, 'Product created successfully and QR code generated!')
            return redirect('product_list')
    else:
        form = ProductForm()

    return render(request, 'inventory/product_form.html', {'form': form, 'title': 'Add New Product'})


@login_required
def transaction_create(request):
    """Create a new transaction"""
    if request.method == 'GET':
        # Pre-populate form with product if specified
        product_id = request.GET.get('product')
        if product_id:
            try:
                product = Product.objects.get(pk=product_id)
                form = InventoryTransactionForm(initial={'product': product}, user=request.user)
            except Product.DoesNotExist:
                form = InventoryTransactionForm(user=request.user)
        else:
            form = InventoryTransactionForm(user=request.user)
        return render(request, 'inventory/transaction_form.html', {'form': form, 'title': 'Add Transaction'})

    if request.method == 'POST':
        form = InventoryTransactionForm(request.POST, request.FILES, user=request.user)
        if form.is_valid():
            form.save()
            return redirect('transaction_list')
        else:
            return render(request, 'inventory/transaction_form.html', {'form': form, 'title': 'Add Transaction'})


def product_detail(request, pk):
    """View to display product details along with QR code"""
    product = get_object_or_404(Product, pk=pk)
    
    # Get recent transactions for this product
    transactions = InventoryTransaction.objects.filter(product=product).order_by('-created_at')[:10]

    # Asset filters for this product
    asset_id_query = request.GET.get('asset_id', '')
    serial_query = request.GET.get('serial_number', '')
    in_stock = request.GET.get('in_stock')  # 'true' | 'false' | None
    location_query = request.GET.get('location', '')

    assets = Asset.objects.filter(product=product)
    if asset_id_query:
        assets = assets.filter(asset_id__icontains=asset_id_query)
    if serial_query:
        assets = assets.filter(serial_number__iexact=serial_query)
    if in_stock in ('true', 'false'):
        assets = assets.filter(in_stock=(in_stock == 'true'))
    if location_query:
        assets = assets.filter(current_location__icontains=location_query)
    assets = assets.order_by('-created_at')
    
    return render(request, 'inventory/product_detail.html', {
        'product': product,
        'transactions': transactions,
        'assets': assets,
        'asset_id_query': asset_id_query,
        'serial_query': serial_query,
        'in_stock_query': in_stock,
        'location_query': location_query,
    })


@login_required
def product_edit(request, pk):
    """Edit an existing product"""
    product = get_object_or_404(Product, pk=pk)
    
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            form.save()
            messages.success(request, 'Product updated successfully!')
            return redirect('product_detail', pk=product.pk)
    else:
        form = ProductForm(instance=product)
    
    return render(request, 'inventory/product_form.html', {
        'form': form, 
        'title': f'Edit {product.name}',
        'product': product
    })


@login_required
def product_delete(request, pk):
    """Delete a product"""
    product = get_object_or_404(Product, pk=pk)
    
    if request.method == 'POST':
        product.delete()
        messages.success(request, f'Product "{product.name}" deleted successfully!')
        return redirect('product_list')
    
    return render(request, 'inventory/product_confirm_delete.html', {'product': product})


def print_qr_code(request, pk):
    """Generate and display QR code for printing"""
    product = get_object_or_404(Product, pk=pk)
    qr_code_image_url = product.qr_code_image.url

    # Determine how many labels to print
    count_param = request.GET.get('count')
    if count_param is None or count_param == 'stock':
        label_count = max(product.current_stock, 0)
    else:
        try:
            label_count = int(count_param)
        except (TypeError, ValueError):
            label_count = 0
        # Safety cap to avoid rendering too many labels accidentally
        label_count = max(0, min(label_count, 1000))

    context = {
        'product': product,
        'qr_code_image_url': qr_code_image_url,
        'labels': range(label_count),
        'label_count': label_count,
    }
    return render(request, 'inventory/print_qr_code.html', context)


@login_required
def supplier_list(request):
    """List all suppliers"""
    suppliers = Supplier.objects.all()
    return render(request, 'inventory/supplier_list.html', {'suppliers': suppliers})


@login_required
def supplier_create(request):
    """Create a new supplier"""
    if request.method == 'POST':
        form = SupplierForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Supplier created successfully!')
            return redirect('supplier_list')
    else:
        form = SupplierForm()
    
    return render(request, 'inventory/supplier_form.html', {'form': form, 'title': 'Add New Supplier'})


@login_required
def supplier_edit(request, pk):
    """Edit an existing supplier"""
    supplier = get_object_or_404(Supplier, pk=pk)
    
    if request.method == 'POST':
        form = SupplierForm(request.POST, instance=supplier)
        if form.is_valid():
            form.save()
            messages.success(request, 'Supplier updated successfully!')
            return redirect('supplier_list')
    else:
        form = SupplierForm(instance=supplier)
    
    return render(request, 'inventory/supplier_form.html', {
        'form': form, 
        'title': f'Edit {supplier.name}',
        'supplier': supplier
    })


@login_required
def supplier_delete(request, pk):
    """Delete a supplier"""
    supplier = get_object_or_404(Supplier, pk=pk)
    
    if request.method == 'POST':
        supplier.delete()
        messages.success(request, f'Supplier "{supplier.name}" deleted successfully!')
        return redirect('supplier_list')
    
    return render(request, 'inventory/supplier_confirm_delete.html', {'supplier': supplier})


@login_required
def transaction_list(request):
    """List all transactions"""
    transactions = (
        InventoryTransaction.objects
        .select_related('product', 'supplier')
        .prefetch_related('asset_movements__asset')
        .order_by('-created_at')
    )

    # Filters by asset_id / serial_number across asset movements
    asset_id_query = request.GET.get('asset_id', '')
    serial_query = request.GET.get('serial_number', '')
    if asset_id_query:
        transactions = transactions.filter(asset_movements__asset__asset_id__icontains=asset_id_query)
    if serial_query:
        transactions = transactions.filter(asset_movements__asset__serial_number__iexact=serial_query)
    transactions = transactions.distinct()
    return render(request, 'inventory/transaction_list.html', {'transactions': transactions})


@login_required
def transaction_edit(request, pk):
    """Edit an existing transaction"""
    transaction = get_object_or_404(InventoryTransaction, pk=pk)
    
    if request.method == 'POST':
        form = InventoryTransactionForm(request.POST, request.FILES, instance=transaction, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Transaction updated successfully!')
            return redirect('transaction_list')
    else:
        form = InventoryTransactionForm(instance=transaction, user=request.user)
    
    return render(request, 'inventory/transaction_form.html', {
        'form': form, 
        'title': f'Edit Transaction',
        'transaction': transaction
    })


@login_required
def transaction_delete(request, pk):
    """Delete a transaction"""
    transaction = get_object_or_404(InventoryTransaction, pk=pk)
    
    if request.method == 'POST':
        transaction.delete()
        messages.success(request, 'Transaction deleted successfully!')
        return redirect('transaction_list')
    
    return render(request, 'inventory/transaction_confirm_delete.html', {'transaction': transaction})


@login_required
def transaction_print(request, pk):
    """Print transaction details"""
    transaction = get_object_or_404(InventoryTransaction, pk=pk)
    return render(request, 'inventory/transaction_print.html', {'transaction': transaction})


@login_required
def reports(request):
    """Generate inventory reports"""
    # Date range parsing (defaults to last 30 days)
    try:
        end_date = datetime.strptime(request.GET.get('end_date', ''), '%Y-%m-%d')
        end_date = timezone.make_aware(end_date) + timedelta(days=1) - timedelta(seconds=1)
    except (TypeError, ValueError):
        end_date = timezone.now()
    try:
        start_date = datetime.strptime(request.GET.get('start_date', ''), '%Y-%m-%d')
        start_date = timezone.make_aware(start_date)
    except (TypeError, ValueError):
        start_date = end_date - timedelta(days=29)

    if start_date > end_date:
        start_date, end_date = end_date - timedelta(days=29), end_date

    days_in_period = max(1, (end_date.date() - start_date.date()).days + 1)

    # Core metrics
    total_inventory_value = Product.objects.aggregate(
        total=Sum(F('current_stock') * F('price'))
    )['total'] or 0

    tx_qs = InventoryTransaction.objects.filter(created_at__date__gte=start_date.date(), created_at__date__lte=end_date.date())
    total_transactions = tx_qs.count()

    # Previous period comparison for transactions
    prev_start = start_date - timedelta(days=days_in_period)
    prev_end = start_date - timedelta(days=1)
    prev_tx_count = InventoryTransaction.objects.filter(created_at__date__gte=prev_start.date(), created_at__date__lte=prev_end.date()).count()
    if prev_tx_count == 0:
        transaction_change = 100.0 if total_transactions > 0 else 0.0
    else:
        transaction_change = ((total_transactions - prev_tx_count) / prev_tx_count) * 100.0

    # Inventory value change placeholder (no historical snapshots stored)
    inventory_value_change = 0.0

    # Low stock metrics
    total_products = Product.objects.count()
    low_stock_products = Product.objects.filter(current_stock__lte=F('minimum_stock'))
    low_stock_count = low_stock_products.count()
    low_stock_percentage = (low_stock_count / total_products * 100.0) if total_products else 0.0

    # Avg daily transactions
    avg_daily_transactions = total_transactions / days_in_period if days_in_period else 0

    # Inventory trend data (daily total value - flat if no snapshots; using current value as placeholder)
    labels = []
    values = []
    for i in range(days_in_period):
        day = start_date.date() + timedelta(days=i)
        labels.append(day.strftime('%Y-%m-%d'))
        values.append(float(total_inventory_value))
    inventory_trend_data = json.dumps({'labels': labels, 'values': values})

    # Transaction volume data (daily counts)
    daily_counts = (
        tx_qs.annotate(day=TruncDate('created_at'))
        .values('day')
        .annotate(count=Count('id'))
        .order_by('day')
    )
    tx_labels = []
    tx_values = []
    daily_map = {c['day'].strftime('%Y-%m-%d'): c['count'] for c in daily_counts}
    for lab in labels:
        tx_labels.append(lab)
        tx_values.append(daily_map.get(lab, 0))
    transaction_volume_data = json.dumps({'labels': tx_labels, 'values': tx_values})

    # Top products by transaction volume
    top_products = (
        tx_qs.values('product__name')
        .annotate(count=Count('id'))
        .order_by('-count')[:5]
    )
    top_products_data = json.dumps({
        'labels': [t['product__name'] for t in top_products],
        'values': [t['count'] for t in top_products],
    })

    # Supplier pie: inventory value by supplier
    supplier_values = (
        Product.objects.values('supplier__name')
        .annotate(value=Sum(F('current_stock') * F('price')))
        .order_by('supplier__name')
    )
    supplier_pie_data = json.dumps({
        'labels': [s['supplier__name'] or 'Unassigned' for s in supplier_values],
        'values': [float(s['value'] or 0) for s in supplier_values],
    })

    # Stock level chart data (sample first 20 products by name)
    sample_products = Product.objects.order_by('name')[:20]
    stock_level_data = json.dumps({
        'labels': [p.name for p in sample_products],
        'current_stock': [p.current_stock for p in sample_products],
        'minimum_stock': [p.minimum_stock for p in sample_products],
    })

    # Stock velocity (simple heuristic by last transaction date)
    slow_moving_products = []
    fast_moving_count = 0
    medium_moving_count = 0
    slow_moving_count = 0
    for p in Product.objects.all():
        last_tx = InventoryTransaction.objects.filter(product=p).order_by('-created_at').first()
        days_since = (timezone.now().date() - (last_tx.created_at.date() if last_tx else p.created_at.date())).days
        if days_since <= 7:
            fast_moving_count += 1
        elif days_since <= 30:
            medium_moving_count += 1
        else:
            slow_moving_count += 1
            setattr(p, 'days_since_last_transaction', days_since)
            slow_moving_products.append(p)
    total_p = total_products or 1
    fast_moving_percentage = fast_moving_count / total_p * 100.0
    medium_moving_percentage = medium_moving_count / total_p * 100.0
    slow_moving_percentage = slow_moving_count / total_p * 100.0

    # Staff performance (by transactions in period)
    staff_perf = (
        tx_qs.values('created_by__username')
        .annotate(transaction_count=Count('id'), total_value=Sum(F('quantity') * F('product__price')))
        .order_by('-transaction_count')
    )
    staff_performance = [
        type('Perf', (), {
            'username': sp['created_by__username'] or 'System',
            'transaction_count': sp['transaction_count'] or 0,
            'total_value': float(sp['total_value'] or 0),
            'get_full_name': '',
        }) for sp in staff_perf
    ]

    # Delivery analytics
    total_deliveries = tx_qs.exclude(delivery_status__isnull=True).count()
    completed_deliveries = tx_qs.filter(delivery_status='delivered').count()
    pending_deliveries = tx_qs.filter(delivery_status='pending').count()
    delivery_completion_rate = (completed_deliveries / total_deliveries * 100.0) if total_deliveries else 0.0

    # Critical alerts (example)
    critical_alerts = []
    if low_stock_count > 0:
        critical_alerts.append({
            'type': 'warning',
            'icon': 'exclamation-triangle',
            'title': 'Low Stock Detected',
            'message': f'{low_stock_count} products are at or below minimum stock.'
        })

    recent_transactions = InventoryTransaction.objects.select_related('product').order_by('-created_at')[:20]

    context = {
        'start_date': start_date,
        'end_date': end_date,
        'days_in_period': days_in_period,
        'total_inventory_value': float(total_inventory_value),
        'inventory_value_change': inventory_value_change,
        'total_transactions': total_transactions,
        'transaction_change': transaction_change,
        'low_stock_count': low_stock_count,
        'low_stock_percentage': low_stock_percentage,
        'avg_daily_transactions': avg_daily_transactions,
        'inventory_trend_data': inventory_trend_data,
        'transaction_volume_data': transaction_volume_data,
        'top_products_data': top_products_data,
        'supplier_pie_data': supplier_pie_data,
        'stock_level_data': stock_level_data,
        'fast_moving_count': fast_moving_count,
        'medium_moving_count': medium_moving_count,
        'slow_moving_count': slow_moving_count,
        'fast_moving_percentage': fast_moving_percentage,
        'medium_moving_percentage': medium_moving_percentage,
        'slow_moving_percentage': slow_moving_percentage,
        'slow_moving_products': slow_moving_products,
        'staff_performance': staff_performance,
        'total_deliveries': total_deliveries,
        'completed_deliveries': completed_deliveries,
        'pending_deliveries': pending_deliveries,
        'delivery_completion_rate': delivery_completion_rate,
        'critical_alerts': critical_alerts,
        'low_stock_products': low_stock_products,
        'recent_transactions': recent_transactions,
    }

    return render(request, 'inventory/reports.html', context)


def landing_page(request):
    """Landing page for the application"""
    return render(request, 'inventory/landing_page.html')


def custom_login_view(request):
    """Custom login view to ensure form is properly passed to template"""
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            user = authenticate(request, username=username, password=password)
            if user is not None:
                login(request, user)
                return redirect('dashboard')
            else:
                messages.error(request, 'Invalid username or password.')
    else:
        form = LoginForm()
    
    return render(request, 'registration/login.html', {'form': form})


def signup_view(request):
    """User registration view"""
    if request.method == 'POST':
        form = StaffRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            username = form.cleaned_data.get('username')
            messages.success(request, f'Account created for {username}!')
            return redirect('login')
    else:
        form = StaffRegistrationForm()
    
    return render(request, 'registration/signup.html', {'form': form})


@login_required
def staff_registration_view(request):
    """Staff registration view (admin only)"""
    if request.method == 'POST':
        form = StaffRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, f'Staff member {user.username} registered successfully!')
            return redirect('staff_list')
    else:
        form = StaffRegistrationForm()
    
    return render(request, 'registration/staff_registration.html', {'form': form})


@login_required
def staff_list_view(request):
    """List all staff members"""
    staff_members = User.objects.filter(is_staff=True).order_by('username')
    return render(request, 'inventory/staff_list.html', {'staff_members': staff_members})


@login_required
def staff_edit_view(request, pk):
    """Edit staff member"""
    staff_member = get_object_or_404(User, pk=pk, is_staff=True)
    
    if request.method == 'POST':
        form = StaffRegistrationForm(request.POST, instance=staff_member)
        if form.is_valid():
            form.save()
            messages.success(request, f'Staff member {staff_member.username} updated successfully!')
            return redirect('staff_list')
    else:
        form = StaffRegistrationForm(instance=staff_member)
    
    return render(request, 'inventory/staff_form.html', {
        'form': form,
        'staff_member': staff_member,
        'title': f'Edit {staff_member.username}'
    })


@login_required
def staff_delete_view(request, pk):
    """Delete staff member"""
    staff_member = get_object_or_404(User, pk=pk, is_staff=True)
    
    if request.method == 'POST':
        staff_member.delete()
        messages.success(request, f'Staff member {staff_member.username} deleted successfully!')
        return redirect('staff_list')
    
    return render(request, 'inventory/staff_confirm_delete.html', {'staff_member': staff_member})


def asset_qr_form(request):
    asset_id = (request.GET.get('asset_id') or '').strip()
    serial = (request.GET.get('serial_number') or '').strip()
    sku = (request.GET.get('sku') or '').strip()
    count_str = (request.GET.get('count') or '').strip()
    labels = []
    # Try to build a sequence when count provided and we can parse a start number
    def pad5(n: int) -> str:
        return f"{n:05d}"
    try:
        count = int(count_str) if count_str else 0
    except ValueError:
        count = 0
    # Normalize inputs
    start_num = None
    if asset_id.upper().startswith('BYD-'):
        try:
            start_num = int(asset_id.split('-', 1)[1])
        except (IndexError, ValueError):
            start_num = None
    if start_num is None and serial.upper().startswith('SMP'):
        try:
            start_num = int(serial[3:])
        except ValueError:
            start_num = None

    if count and start_num is not None:
        for i in range(start_num, start_num + count):
            labels.append({
                'asset_id': f"BYD-{pad5(i)}",
                'serial': f"SMP{pad5(i)}",
                'sku': sku,
            })
    elif asset_id or serial or sku:
        # Single label from provided values
        norm_asset = ''
        norm_serial = ''
        if asset_id:
            if asset_id.upper().startswith('BYD-'):
                try:
                    n = int(asset_id.split('-', 1)[1])
                    norm_asset = f"BYD-{pad5(n)}"
                    norm_serial = norm_serial or f"SMP{pad5(n)}"
                except (IndexError, ValueError):
                    norm_asset = asset_id
            else:
                norm_asset = asset_id
        if serial:
            if serial.upper().startswith('SMP'):
                try:
                    n = int(serial[3:])
                    norm_serial = f"SMP{pad5(n)}"
                    norm_asset = norm_asset or f"BYD-{pad5(n)}"
                except ValueError:
                    norm_serial = serial
            else:
                norm_serial = serial
        labels.append({
            'asset_id': norm_asset,
            'serial': norm_serial,
            'sku': sku,
        })

    return render(request, 'inventory/asset_qr_form.html', {
        'labels': labels,
        'asset_id_value': asset_id,
        'serial_value': serial,
        'sku_value': sku,
        'count_value': count_str,
    })


def asset_qr_generate(request):
    asset_id = (request.POST.get('asset_id') or request.GET.get('asset_id') or '').strip()
    serial = (request.POST.get('serial_number') or request.GET.get('serial_number') or '').strip()
    product_sku = (request.POST.get('sku') or request.GET.get('sku') or '').strip()
    # Normalize values
    if asset_id and not asset_id.upper().startswith('BYD-'):
        asset_id = f"BYD-{asset_id}"
    if serial and not serial.upper().startswith('SMP'):
        serial = f"SMP{serial}"
    qr_data_parts = []
    if asset_id:
        qr_data_parts.append(f"ASSET:{asset_id}")
    if serial:
        qr_data_parts.append(f"SERIAL:{serial}")
    if product_sku:
        qr_data_parts.append(f"PRODUCT:{product_sku}")
    if not qr_data_parts:
        messages.error(request, 'Provide Asset ID and/or Serial Number to generate a QR.')
        return render(request, 'inventory/asset_qr_form.html')
    qr = qrcode.QRCode(version=1, error_correction=qrcode.constants.ERROR_CORRECT_L, box_size=10, border=4)
    qr.add_data('|'.join(qr_data_parts))
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    response = HttpResponse(content_type='image/png')
    img.save(response, 'PNG')
    return response


def asset_qr_view(request, asset_id: str):
    # Accept either BYD-xxxxx or SMPxxxxx as the path component
    asset = None
    if asset_id.upper().startswith('SMP'):
        # Lookup by serial number
        try:
            serial_num = int(asset_id[3:])
            asset = Asset.objects.get(serial_number=serial_num)
        except (ValueError, Asset.DoesNotExist):
            asset = None
    else:
        try:
            asset = Asset.objects.get(asset_id=asset_id)
        except Asset.DoesNotExist:
            asset = None

    if asset is not None:
        # Build a QR containing both formatted ID and serial from DB
        qr_data = f"ASSET:{asset.formatted_asset_id}|SERIAL:{asset.formatted_serial}|PRODUCT:{asset.product.sku}"
    else:
        # Fallback: generate a QR using provided path even if not in DB
        asset_id_norm = asset_id.strip()
        serial_norm = ''
        # If path is SMPxxxxx, use as serial; derive BYD-xxxxx presentation if digits found
        if asset_id_norm.upper().startswith('SMP'):
            try:
                n = int(asset_id_norm[3:])
                serial_norm = f"SMP{n:05d}"
                asset_id_norm = f"BYD-{n:05d}"
            except ValueError:
                serial_norm = asset_id_norm
        # If path looks like BYD-xxxxx, derive SMPxxxxx too
        elif asset_id_norm.upper().startswith('BYD-'):
            try:
                n = int(asset_id_norm.split('-', 1)[1])
                serial_norm = f"SMP{n:05d}"
                asset_id_norm = f"BYD-{n:05d}"
            except (IndexError, ValueError):
                pass
        qr_parts = [f"ASSET:{asset_id_norm}"]
        if serial_norm:
            qr_parts.append(f"SERIAL:{serial_norm}")
        # PRODUCT unknown in fallback; omit
        qr = qrcode.QRCode(version=1, error_correction=qrcode.constants.ERROR_CORRECT_L, box_size=10, border=4)
        qr.add_data('|'.join(qr_parts))
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        response = HttpResponse(content_type='image/png')
        img.save(response, 'PNG')
        return response

    qr = qrcode.QRCode(version=1, error_correction=qrcode.constants.ERROR_CORRECT_L, box_size=10, border=4)
    qr.add_data(qr_data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    response = HttpResponse(content_type='image/png')
    img.save(response, 'PNG')
    return response


def asset_qr_print(request):
    # Inputs: start BYD or SMP, count, optional sku and title
    asset_id = (request.GET.get('asset_id') or '').strip()
    serial = (request.GET.get('serial_number') or '').strip()
    sku = (request.GET.get('sku') or '').strip()
    title = (request.GET.get('title') or 'QR Labels').strip()
    try:
        count = int(request.GET.get('count') or '1')
    except ValueError:
        count = 1
    # Determine start number
    start_num = None
    if asset_id.upper().startswith('BYD-'):
        try:
            start_num = int(asset_id.split('-', 1)[1])
        except (IndexError, ValueError):
            pass
    if start_num is None and serial.upper().startswith('SMP'):
        try:
            start_num = int(serial[3:])
        except ValueError:
            pass
    if start_num is None:
        # Default start at 1
        start_num = 1
    labels = []
    for i in range(start_num, start_num + max(0, count)):
        labels.append({
            'asset_id': f"BYD-{i:05d}",
            'serial': f"SMP{i:05d}",
            'sku': sku,
        })
    return render(request, 'inventory/asset_qr_print.html', {
        'title': title,
        'labels': labels,
    })