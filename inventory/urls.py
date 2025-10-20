from django.urls import path
from . import views
from django.contrib.auth import views as auth_views
from django.shortcuts import redirect  # Import the redirect function

urlpatterns = [
    # Redirect from the root URL to /beyond/
    path('', lambda request: redirect('landing_page')),  # Redirect to the landing page

    # Landing Page (the first page a user will see)
    path('beyond/', views.landing_page, name='landing_page'),  # This will be the first page

    # Authentication URLs
    path('beyond/login/', views.custom_login_view, name='login'),  # Custom login view
    path('beyond/logout/', auth_views.LogoutView.as_view(), name='logout'),  # Logout view
    path('beyond/signup/', views.signup_view, name='signup'),  # Sign up for new users
    path('beyond/password_reset/', auth_views.PasswordResetView.as_view(), name='password_reset'),
    path('beyond/password_reset/done/', auth_views.PasswordResetDoneView.as_view(), name='password_reset_done'),
    path('beyond/reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(), name='password_reset_confirm'),
    path('beyond/reset/done/', auth_views.PasswordResetCompleteView.as_view(), name='password_reset_complete'),

    # Dashboard (after login)
    path('beyond/dashboard/', views.dashboard, name='dashboard'),

    # Product URLs
    path('beyond/products/', views.product_list, name='product_list'),  # List products
    path('beyond/products/create/', views.product_create, name='product_create'),  # Create a product
    path('beyond/products/<int:pk>/', views.product_detail, name='product_detail'),  # Product detail page
    path('beyond/products/<int:pk>/edit/', views.product_edit, name='product_edit'),  # Edit a product
    path('beyond/products/<int:pk>/delete/', views.product_delete, name='product_delete'),  # Delete a product
    path('beyond/products/<int:pk>/print_qr_code/', views.print_qr_code, name='print_qr_code'),

    # Supplier URLs
    path('beyond/suppliers/', views.supplier_list, name='supplier_list'),  # List suppliers
    path('beyond/suppliers/create/', views.supplier_create, name='supplier_create'),  # Create a supplier
    path('beyond/suppliers/<int:pk>/edit/', views.supplier_edit, name='supplier_edit'),  # Edit a supplier
    path('beyond/suppliers/<int:pk>/delete/', views.supplier_delete, name='supplier_delete'),  # Delete a supplier

    # Transaction URLs
    path('beyond/transactions/', views.transaction_list, name='transaction_list'),  # List transactions
    path('beyond/transactions/create/', views.transaction_create, name='transaction_create'),  # Create a transaction
    path('beyond/transactions/<int:pk>/edit/', views.transaction_edit, name='transaction_edit'),  # Edit a transaction
    path('beyond/transactions/<int:pk>/delete/', views.transaction_delete, name='transaction_delete'),  # Delete a transaction
    path('beyond/transactions/<int:pk>/print/', views.transaction_print, name='transaction_print'),  # Print a transaction

    # Reports
    path('beyond/reports/', views.reports, name='reports'),  # View reports

    # Staff Management URLs (accessible by Admin)
    path('beyond/staff/register/', views.staff_registration_view, name='staff_registration'),  # Register a staff member
    path('beyond/staff/', views.staff_list_view, name='staff_list'),  # List staff members
    path('beyond/staff/edit/<int:pk>/', views.staff_edit_view, name='staff_edit'),  # Edit staff
    path('beyond/staff/delete/<int:pk>/', views.staff_delete_view, name='staff_delete'),  # Delete staff

    # Asset QR
    path('beyond/assets/qr/', views.asset_qr_form, name='asset_qr_form'),
    path('beyond/assets/qr/generate', views.asset_qr_generate, name='asset_qr_generate'),
    path('beyond/assets/qr/print', views.asset_qr_print, name='asset_qr_print'),
    path('beyond/assets/<str:asset_id>/qr/', views.asset_qr_view, name='asset_qr_view'),
]
