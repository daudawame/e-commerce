from decimal import Decimal

from django.db import migrations


def add_default_delivery_area(apps, schema_editor):
    """Ensure checkout always has at least one admin-editable delivery area."""
    DeliveryArea = apps.get_model('store', 'DeliveryArea')
    DeliveryArea.objects.get_or_create(
        name='Dwangwa Trading Centre',
        defaults={
            'fee': Decimal('0.00'),
            'is_active': True,
            'instructions': 'Delivery within Dwangwa Trading Centre and nearby areas.',
        },
    )


class Migration(migrations.Migration):
    dependencies = [
        ('store', '0004_alter_bulkenquiry_product_requested'),
    ]

    operations = [
        migrations.RunPython(add_default_delivery_area, migrations.RunPython.noop),
    ]
