"""Iteración 9, paso 5: costo unitario efectivo en el pedido y en la ficha (COM-8)."""

import datetime
from decimal import Decimal

import pytest

from compras.costos import con_subtotal_del_pedido, precio_efectivo
from compras.models import LineaPedido, Moneda, Pedido, Tienda
from inventario.models import Categoria, Componente

pytestmark = pytest.mark.django_db
FECHA = datetime.date(2026, 11, 2)


@pytest.fixture
def esp():
    return Componente.objects.create(nombre='ESP32', categoria=Categoria.objects.first())


def pedido(esp, precio, cantidad=2, **datos):
    p = Pedido.objects.create(
        tienda=Tienda.objects.get_or_create(nombre='Tienda XQ')[0], fecha_compra=FECHA, **datos
    )
    LineaPedido.objects.create(
        pedido=p, componente=esp, cantidad=cantidad, precio_unitario=Decimal(precio)
    )
    return p


def test_en_dolares_con_lo_pagado_en_pesos(cliente_admin, esp):
    # 2 × US$ 2,50 + US$ 1 de envío = US$ 6; se pagaron $ 6.000: cada unidad, $ 2.500.
    p = pedido(esp, '2.50', moneda=Moneda.USD, envio=Decimal(1), total_clp=6000)
    html = cliente_admin.get(p.get_absolute_url()).content.decode()
    assert '$\xa02.500 todo incluido' in html
    ficha = cliente_admin.get(esp.get_absolute_url()).content.decode()
    assert '$\xa02.500 todo incluido' in ficha


def test_en_pesos_con_envio_repartido(cliente_admin, esp):
    # 2 × $ 1.000 + $ 500 de envío: cada unidad, $ 1.250.
    p = pedido(esp, '1000', envio=Decimal(500))
    assert '$\xa01.250 todo incluido' in cliente_admin.get(p.get_absolute_url()).content.decode()


def test_si_es_igual_al_precio_no_se_repite(cliente_admin, esp):
    p = pedido(esp, '1000')
    assert 'todo incluido</div>' not in cliente_admin.get(p.get_absolute_url()).content.decode()


def test_en_dolares_sin_lo_pagado_en_pesos_no_se_inventa(cliente_admin, esp):
    p = pedido(esp, '2.50', moneda=Moneda.USD)
    assert 'todo incluido</div>' not in cliente_admin.get(p.get_absolute_url()).content.decode()
    linea = con_subtotal_del_pedido(LineaPedido.objects).select_related('pedido').get()
    assert precio_efectivo(linea, linea.subtotal_pedido) is None


def test_el_subtotal_es_el_de_todo_el_pedido(esp):
    p = pedido(esp, '1000', envio=Decimal(300))
    otro = Componente.objects.create(nombre='Otro', categoria=esp.categoria)
    LineaPedido.objects.create(pedido=p, componente=otro, cantidad=1, precio_unitario=1000)
    # Subtotal $ 3.000; el envío se reparte: $ 100 por cada $ 1.000.
    for linea in con_subtotal_del_pedido(LineaPedido.objects).select_related('pedido'):
        assert linea.subtotal_pedido == 3000
        assert precio_efectivo(linea, linea.subtotal_pedido) == 1100


def test_ficha_en_consultas_acotadas(cliente_admin, esp, django_assert_max_num_queries):
    for _ in range(5):
        pedido(esp, '1000', envio=Decimal(100))
    with django_assert_max_num_queries(14):
        cliente_admin.get(esp.get_absolute_url())
