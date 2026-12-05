"""Iteración 3: modelos de compras (COM-1…3, COM-9, D-019…D-021)."""

from datetime import date
from decimal import Decimal

import pytest
from auditlog.models import LogEntry
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.db.models import ProtectedError

from compras.models import (
    ESTADOS_ELEGIBLES,
    EstadoPedido,
    LineaPedido,
    Moneda,
    Pedido,
    PorComprar,
    Tienda,
)
from inventario.models import Categoria, Componente

pytestmark = pytest.mark.django_db


@pytest.fixture
def componente():
    return Componente.objects.create(
        nombre='BME280', categoria=Categoria.objects.get(nombre='ESP32')
    )


@pytest.fixture
def pedido():
    return Pedido.objects.create(
        tienda=Tienda.objects.get(nombre='AliExpress'),
        fecha_compra=date(2026, 11, 20),
        moneda=Moneda.USD,
        envio=Decimal('1.50'),
        impuestos=Decimal('0.99'),
    )


def test_tiendas_iniciales():
    assert list(Tienda.objects.values_list('nombre', flat=True)) == [
        'AliExpress',
        'Amazon',
        'Mercado Libre',
    ]
    assert Tienda.objects.get(nombre='Mercado Libre').sitio_web == 'https://www.mercadolibre.cl/'


def test_pedido_por_omision(pedido):
    p = Pedido.objects.create(tienda=pedido.tienda)
    assert (p.estado, p.moneda, p.envio) == (EstadoPedido.PEDIDO, Moneda.CLP, Decimal('0'))
    assert p.se_puede_recibir and not p.recibido


def test_nombre(pedido):
    assert str(pedido) == 'AliExpress del 20 de noviembre de 2026'


def test_totales(pedido, componente):
    LineaPedido.objects.create(
        pedido=pedido, componente=componente, cantidad=3, precio_unitario=Decimal('2.10')
    )
    LineaPedido.objects.create(
        pedido=pedido, componente=componente, cantidad=1, precio_unitario=Decimal('0.40')
    )
    assert pedido.subtotal() == Decimal('6.70')
    assert pedido.total() == Decimal('9.19')  # + envío + impuestos


def test_pedido_sin_lineas_suma_cero(pedido):
    assert pedido.subtotal() == Decimal('0')


def test_recibido_no_se_elige_a_mano():
    assert EstadoPedido.RECIBIDO not in ESTADOS_ELEGIBLES
    assert len(ESTADOS_ELEGIBLES) == 4


def test_montos_no_negativos(pedido):
    pedido.envio = Decimal('-1')
    with pytest.raises(ValidationError):
        pedido.full_clean()


def test_linea_exige_cantidad_positiva(pedido, componente):
    linea = LineaPedido(pedido=pedido, componente=componente, cantidad=0)
    with pytest.raises(ValidationError):
        linea.full_clean()


def test_url_del_producto_solo_http(pedido, componente):
    linea = LineaPedido(
        pedido=pedido, componente=componente, cantidad=1, url_producto='javascript:alert(1)'
    )
    with pytest.raises(ValidationError):
        linea.full_clean()


def test_componente_comprado_no_se_borra(pedido, componente):
    LineaPedido.objects.create(pedido=pedido, componente=componente, cantidad=1)
    with pytest.raises(ProtectedError):
        componente.delete()


def test_tienda_con_pedidos_no_se_borra(pedido):
    with pytest.raises(ProtectedError):
        pedido.tienda.delete()


def test_borrar_pedido_borra_sus_lineas(pedido, componente):
    LineaPedido.objects.create(pedido=pedido, componente=componente, cantidad=1)
    pedido.delete()
    assert not LineaPedido.objects.exists()


def test_por_comprar_una_fila_por_componente(componente):
    PorComprar.objects.create(componente=componente, cantidad=2)
    with pytest.raises(IntegrityError):
        PorComprar.objects.create(componente=componente)


def test_pedidos_quedan_auditados(pedido):
    assert LogEntry.objects.get_for_object(pedido).exists()


def test_admin_no_cambia_el_estado(cliente_admin, pedido):
    html = cliente_admin.get(f'/admin/compras/pedido/{pedido.pk}/change/').content.decode()
    assert 'name="estado"' not in html
    assert cliente_admin.get('/admin/compras/tienda/add/').status_code == 200
