# Beyond Inventory System

A comprehensive Django-based inventory management system designed to streamline business operations with advanced features including barcode generation, delivery tracking, and real-time stock management.

## 🚀 Features

### Core Inventory Management
- **Product Management**: Complete CRUD operations for products with SKU tracking
- **Stock Tracking**: Real-time inventory levels with automatic stock updates
- **Low Stock Alerts**: Automatic notifications when products fall below minimum stock levels
- **Supplier Management**: Comprehensive supplier database with contact information

### Advanced Asset Tracking System
- **Per-Unit Asset Tracking**: Individual asset tracking with unique Asset IDs (BYD-xxxxx) and Serial Numbers (SMPxxxxx)
- **Asset Movement History**: Complete audit trail of asset locations and movements
- **Asset Allocation**: FIFO-based asset allocation for stock-out transactions
- **Asset Status Tracking**: Track which assets are in-stock vs. allocated/shipped
- **Asset QR Codes**: Generate QR codes for individual assets with embedded data
- **Bulk QR Generation**: Print multiple asset QR codes in printable sheets

### Advanced Features
- **QR Code Generation**: Automatic QR code generation for products and individual assets
- **Clickable Product Images**: Click on product images to navigate to product details
- **Delivery Tracking**: Complete delivery management with status tracking
- **Transaction History**: Detailed audit trail of all inventory movements
- **Photo Documentation**: Upload delivery photos and product images
- **Print Functionality**: Print QR codes, asset labels, and transaction receipts
- **Enhanced Forms**: Professional form layouts with detailed instructions and validation

### User Management
- **Multi-user Support**: Staff registration and management
- **Role-based Access**: Admin and staff user roles
- **Authentication**: Secure login/logout with password reset functionality

### Reporting & Analytics
- **Dashboard Analytics**: Real-time inventory overview
- **Transaction Reports**: Comprehensive transaction history
- **Inventory Valuation**: Total inventory value calculations
- **Low Stock Reports**: Automated low stock notifications

## 🛠️ Technology Stack

- **Backend**: Django 5.2.6
- **Database**: SQLite3 (easily configurable for PostgreSQL/MySQL)
- **Frontend**: HTML5, CSS3, Bootstrap
- **Image Processing**: Pillow (PIL)
- **QR Code Generation**: qrcode[pil]
- **Python Version**: 3.11+

## 📋 Prerequisites

- Python 3.11 or higher
- pip (Python package installer)
- Virtual environment (recommended)

## 🚀 Installation

### 1. Clone the Repository
```bash
git clone <repository-url>
cd Beyond-Inventory-System
```

### 2. Create Virtual Environment
```bash
python -m venv inventory_env
```

### 3. Activate Virtual Environment

**Windows:**
```bash
inventory_env\Scripts\activate
```

**macOS/Linux:**
```bash
source inventory_env/bin/activate
```

### 4. Install Dependencies
```bash
pip install -r requirements.txt
```

Or install manually:
```bash
pip install django>=5.2.6 pillow>=11.3.0 qrcode[pil]
```

### 5. Database Setup
```bash
python manage.py makemigrations
python manage.py migrate
```

### 6. Create Superuser
```bash
python manage.py createsuperuser
```

### 7. Run Development Server
```bash
python manage.py runserver
```

The application will be available at `http://127.0.0.1:8000/`

## 📁 Project Structure

```
Beyond-Inventory-System/
├── inventory/                    # Main Django app
│   ├── models.py                # Database models
│   ├── views.py                 # View functions
│   ├── urls.py                  # URL patterns
│   ├── forms.py                 # Django forms
│   ├── admin.py                 # Admin interface
│   ├── templates/               # HTML templates
│   │   ├── inventory/           # App-specific templates
│   │   └── registration/        # Auth templates
│   ├── static/                  # Static files (CSS, JS, images)
│   └── migrations/              # Database migrations
├── inventory_system/             # Django project settings
│   ├── settings.py              # Project configuration
│   ├── urls.py                  # Main URL configuration
│   └── wsgi.py                  # WSGI configuration
├── media/                       # User-uploaded files
│   ├── qr_codes/                # Generated QR code images
│   ├── product_images/          # Product photos
│   ├── transaction_images/      # Delivery photos
│   └── receipts/                # Receipt documents
├── db.sqlite3                   # SQLite database
└── manage.py                    # Django management script
```

## 🎯 Usage Guide

### Getting Started

1. **Access the System**: Navigate to `http://127.0.0.1:8000/beyond/`
2. **Login**: Use your superuser credentials or register a new account
3. **Dashboard**: View inventory overview and recent activity

### Managing Products

1. **Add Products**: Navigate to Products → Create Product
2. **Product Details**: Include name, SKU, description, price, and minimum stock
3. **QR Code Generation**: QR codes are automatically generated for each product
4. **Product Images**: Upload product photos for better identification
5. **Clickable Images**: Click on product images to view detailed information
6. **Asset Tracking**: View individual assets associated with each product
7. **Asset Filtering**: Filter assets by Asset ID, Serial Number, location, and status

### Managing Suppliers

1. **Add Suppliers**: Navigate to Suppliers → Create Supplier
2. **Supplier Information**: Include contact details and address
3. **Link Products**: Associate products with suppliers

### Inventory Transactions

1. **Stock In**: Add inventory to your system
   - Automatically generates Asset IDs (BYD-xxxxx) and Serial Numbers (SMPxxxxx)
   - Creates individual asset records for each unit
   - Logs asset movements and locations
2. **Stock Out**: Remove inventory from your system
   - Select specific assets or use FIFO allocation
   - Updates asset status and location tracking
   - Maintains complete audit trail
3. **Delivery Tracking**: Track delivery status and upload proof photos
4. **Transaction History**: View complete audit trail with asset details
5. **Enhanced Form**: Professional layout with detailed instructions for notes and remarks

### Asset Management

1. **Asset QR Generation**: Navigate to Print QR Code → Generate Asset QR
2. **Individual Asset QR**: Create QR codes for specific Asset IDs or Serial Numbers
3. **Bulk QR Printing**: Generate printable sheets with multiple asset QR codes
4. **Asset Tracking**: View asset movement history and current locations
5. **Asset Status**: Monitor which assets are in-stock vs. allocated/shipped
6. **Asset Search**: Filter and search assets by ID, serial number, or location

### Asset Tracking System

The Beyond Inventory System features a comprehensive per-unit asset tracking system that provides complete visibility into individual inventory items:

#### Asset ID Format
- **Asset IDs**: BYD-00001, BYD-00002, BYD-00003, etc.
- **Serial Numbers**: SMP00001, SMP00002, SMP00003, etc.
- **Sequential Generation**: Automatic, atomic serial number generation ensures uniqueness

#### Asset Lifecycle Management
1. **Asset Creation**: Automatically generated during Stock In transactions
2. **Asset Allocation**: FIFO-based allocation during Stock Out transactions
3. **Location Tracking**: Complete audit trail of asset movements
4. **Status Management**: Track in-stock vs. allocated/shipped status
5. **QR Code Integration**: Individual QR codes for each asset

#### Asset QR Code Features
- **Embedded Data**: QR codes contain Asset ID, Serial Number, and Product SKU
- **Printable Labels**: Generate individual or bulk QR code labels
- **Flexible Generation**: Create QR codes for existing or arbitrary asset IDs
- **Print Optimization**: Print-ready sheets with proper formatting

## 🔧 Configuration

### Database Configuration
The system uses SQLite by default. To use PostgreSQL or MySQL, update `settings.py`:

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'your_database_name',
        'USER': 'your_username',
        'PASSWORD': 'your_password',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}
```

### Email Configuration
Configure email settings in `settings.py` for password reset functionality:

```python
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = 'your_email@gmail.com'
EMAIL_HOST_PASSWORD = 'your_app_password'
```

### File Upload Settings
Adjust file upload limits in `settings.py`:

```python
FILE_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024  # 10MB
DATA_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024  # 10MB
MAX_UPLOAD_SIZE = 10 * 1024 * 1024  # 10MB
```

## 📊 Key Models

### Product Model
- **Fields**: name, sku, description, price, current_stock, minimum_stock, supplier, image, qr_code_image
- **Features**: Automatic QR code generation, stock validation, low stock detection, asset relationship management

### InventoryTransaction Model
- **Fields**: transaction_id, product, supplier, transaction_type, quantity, delivery tracking fields
- **Features**: Automatic stock updates, transaction validation, delivery status tracking, asset creation/allocation

### Supplier Model
- **Fields**: name, contact_email, contact_phone, address
- **Features**: Complete supplier information management, cascade deletion protection

### Asset Model
- **Fields**: product, serial_number, asset_id, in_stock, current_location, created_by_transaction
- **Features**: Unique Asset ID (BYD-xxxxx) and Serial Number (SMPxxxxx) generation, location tracking, status management

### AssetMovement Model
- **Fields**: asset, transaction, from_location, to_location, created_at
- **Features**: Complete audit trail of asset movements and location changes

### AssetSerialCounter Model
- **Fields**: last_value
- **Features**: Atomic serial number generation ensuring unique sequential IDs

## 🔒 Security Features

- **CSRF Protection**: Built-in Django CSRF protection
- **Authentication**: Secure user authentication system
- **Input Validation**: Comprehensive form validation
- **File Upload Security**: Secure file handling with validation
- **SQL Injection Protection**: Django ORM protection

## 🚀 Deployment

### Production Deployment

1. **Environment Variables**: Set production environment variables
2. **Database**: Configure production database (PostgreSQL recommended)
3. **Static Files**: Collect static files: `python manage.py collectstatic`
4. **Security**: Update `DEBUG = False` and set `SECRET_KEY`
5. **Web Server**: Deploy with Gunicorn + Nginx or similar

### Environment Variables
```bash
export DEBUG=False
export SECRET_KEY='your-production-secret-key'
export DATABASE_URL='postgresql://user:pass@localhost/dbname'
export CSRF_TRUSTED_ORIGINS='https://yourdomain.com'
```

## 🐛 Troubleshooting

### Common Issues

1. **Migration Errors**: Run `python manage.py migrate --run-syncdb`
2. **Static Files Not Loading**: Run `python manage.py collectstatic`
3. **Permission Errors**: Ensure proper file permissions for media directory
4. **Database Locked**: Check for running Django processes

### Debug Mode
Enable debug mode in development:
```python
DEBUG = True
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature-name`
3. Commit changes: `git commit -am 'Add feature'`
4. Push to branch: `git push origin feature-name`
5. Submit a pull request

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 📞 Support

For support and questions:
- Create an issue in the repository
- Contact the development team
- Check the documentation for common solutions

## 🔄 Version History

- **v1.0.0**: Initial release with core inventory management
- **v1.1.0**: Added QR code generation and delivery tracking
- **v1.2.0**: Enhanced reporting and staff management
- **v1.3.0**: Improved UI/UX and performance optimizations
- **v1.4.0**: Clickable product images and QR code migration from barcodes
- **v1.5.0**: Advanced asset tracking system with per-unit tracking
- **v1.6.0**: Enhanced forms, asset QR generation, and improved user experience

## 🎯 Future Enhancements

- [ ] Mobile app development
- [ ] Advanced analytics dashboard with asset tracking metrics
- [ ] Integration with external APIs
- [ ] Multi-location inventory support
- [ ] Automated reorder suggestions
- [ ] QR code scanning functionality
- [ ] Mobile barcode/QR scanner integration
- [ ] Asset maintenance tracking
- [ ] Advanced reporting with asset-level analytics
- [ ] Integration with accounting systems

---

**Beyond Inventory System** - Streamlining your business operations with modern inventory management.