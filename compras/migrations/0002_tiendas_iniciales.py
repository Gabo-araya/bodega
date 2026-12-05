"""Tiendas iniciales (D-020). Las demás se agregan en el admin."""

from django.db import migrations

TIENDAS = [
    ('AliExpress', 'https://www.aliexpress.com/'),
    ('Amazon', 'https://www.amazon.com/'),
    ('Mercado Libre', 'https://www.mercadolibre.cl/'),
]


def crear(apps, schema_editor):
    Tienda = apps.get_model('compras', 'Tienda')
    for nombre, sitio in TIENDAS:
        Tienda.objects.get_or_create(nombre=nombre, defaults={'sitio_web': sitio})


def borrar(apps, schema_editor):
    Tienda = apps.get_model('compras', 'Tienda')
    # Solo las que no tienen pedidos: un pedido protege a su tienda.
    Tienda.objects.filter(nombre__in=[n for n, _ in TIENDAS], pedidos__isnull=True).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('compras', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(crear, borrar),
    ]
