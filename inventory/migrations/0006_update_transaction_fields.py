# Manual migration to update transaction fields
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('inventory', '0005_add_delivery_tracking_fields'),
    ]

    operations = [
        # Remove receipt field
        migrations.RemoveField(
            model_name='inventorytransaction',
            name='receipt',
        ),
        
        # Add supplier field
        migrations.AddField(
            model_name='inventorytransaction',
            name='supplier',
            field=models.ForeignKey(default=1, on_delete=django.db.models.deletion.CASCADE, to='inventory.supplier'),
        ),
        
        # Add deliverer phone field
        migrations.AddField(
            model_name='inventorytransaction',
            name='deliverer_phone',
            field=models.CharField(default='000-000-0000', help_text='Phone number of delivery person', max_length=20),
        ),
        
        # Update delivery status choices and set default for existing records
        migrations.RunSQL(
            "UPDATE inventory_inventorytransaction SET delivery_status = 'delivered' WHERE delivery_status IS NULL OR delivery_status = '';",
            reverse_sql="UPDATE inventory_inventorytransaction SET delivery_status = NULL WHERE delivery_status = 'delivered';"
        ),
        migrations.AlterField(
            model_name='inventorytransaction',
            name='delivery_status',
            field=models.CharField(choices=[('pending', 'Being Delivered'), ('delivered', 'Delivered')], help_text='Current delivery status', max_length=20),
        ),
        
        # Set default values for existing records before making fields required
        migrations.RunSQL(
            "UPDATE inventory_inventorytransaction SET notes = 'Transaction record' WHERE notes IS NULL OR notes = '';",
            reverse_sql=""
        ),
        migrations.RunSQL(
            "UPDATE inventory_inventorytransaction SET from_location = 'Warehouse' WHERE from_location IS NULL OR from_location = '';",
            reverse_sql=""
        ),
        migrations.RunSQL(
            "UPDATE inventory_inventorytransaction SET to_location = 'Customer location' WHERE to_location IS NULL OR to_location = '';",
            reverse_sql=""
        ),
        migrations.RunSQL(
            "UPDATE inventory_inventorytransaction SET delivery_place = 'Standard delivery location' WHERE delivery_place IS NULL OR delivery_place = '';",
            reverse_sql=""
        ),
        migrations.RunSQL(
            "UPDATE inventory_inventorytransaction SET delivered_by = 'Delivery person' WHERE delivered_by IS NULL OR delivered_by = '';",
            reverse_sql=""
        ),
        
        # Make fields required (remove blank=True, null=True)
        migrations.AlterField(
            model_name='inventorytransaction',
            name='notes',
            field=models.TextField(help_text='Transaction notes'),
        ),
        migrations.AlterField(
            model_name='inventorytransaction',
            name='from_location',
            field=models.CharField(help_text='Origin/pickup location', max_length=300),
        ),
        migrations.AlterField(
            model_name='inventorytransaction',
            name='to_location',
            field=models.CharField(help_text='Destination/delivery location', max_length=300),
        ),
        migrations.AlterField(
            model_name='inventorytransaction',
            name='delivery_place',
            field=models.CharField(help_text='Delivery location/address', max_length=500),
        ),
        migrations.AlterField(
            model_name='inventorytransaction',
            name='delivered_by',
            field=models.CharField(help_text='Name of delivery person', max_length=200),
        ),
    ]