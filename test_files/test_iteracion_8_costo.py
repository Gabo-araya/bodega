"""Iteración 8, paso 4: costo estimado de un proyecto (PRY-6, D-039)."""

import datetime
from decimal import Decimal

import pytest

from compras.models import EstadoPedido, LineaPedido, Moneda, Pedido, Tienda
from inventario.models import Categoria, Componente
from proyectos.costos import NUNCA_COMPRADO, SIN_TOTAL_EN_PESOS, costo, semestre
from proyectos.models import Material, Proyecto, Situacion

pytestmark = pytest.mark.django_db


@pytest.fixture
def tienda():
    return Tienda.objects.create(nombre='Tienda XQ')


@pytest.fixture
def componentes():
    categoria = Categoria.objects.first()
    return [Componente.objects.create(nombre=n, categoria=categoria) for n in ('A', 'B', 'C')]


def compra(tienda, componente, precio, fecha, moneda=Moneda.CLP, **pedido):
    p = Pedido.objects.create(tienda=tienda, fecha_compra=fecha, moneda=moneda, **pedido)
    LineaPedido.objects.create(
        pedido=p, componente=componente, cantidad=2, precio_unitario=Decimal(precio)
    )
    return p


def test_semestre():
    assert semestre(datetime.date(2026, 6, 30)) == '1.er semestre 2026'
    assert semestre(datetime.date(2026, 7, 1)) == '2.º semestre 2026'


def test_ultima_compra_con_envio_repartido(tienda, componentes):
    a = componentes[0]
    compra(tienda, a, 500, datetime.date(2025, 3, 1))
    # 2 × 1.000 + 500 de envío: cada unidad cuesta 1.250.
    compra(tienda, a, 1000, datetime.date(2026, 8, 1), envio=Decimal(500))
    p = Proyecto.objects.create(nombre='P')
    Material.objects.create(proyecto=p, componente=a, cantidad=3)
    c = costo(p.materiales.select_related('componente'))
    assert c.total == 3750 and c.materiales[0].unitario == 1250
    assert c.semestres == 'precios del 2.º semestre 2026'


def test_lo_pagado_en_pesos_manda_y_convierte_dolares(tienda, componentes):
    a, b, _ = componentes
    # US$ 2 × 5 + US$ 2 de envío = US$ 12, pagados $ 11.400: $ 950 por dólar.
    compra(tienda, a, 5, datetime.date(2025, 2, 1), Moneda.USD, envio=2, total_clp=11400)
    compra(tienda, b, 5, datetime.date(2025, 2, 1), Moneda.USD)  # Sin total en pesos
    p = Proyecto.objects.create(nombre='P')
    Material.objects.create(proyecto=p, componente=a, cantidad=1)
    Material.objects.create(proyecto=p, componente=b, cantidad=1)
    c = costo(p.materiales.all())
    assert c.total == 4750  # 5 × 950
    assert [cm.precio.falta for cm in c.sin_precio] == [SIN_TOTAL_EN_PESOS]


def test_por_situacion_y_sin_compras(tienda, componentes):
    a, b, nunca = componentes
    compra(tienda, a, 100, datetime.date(2024, 1, 1))
    compra(tienda, b, 300, datetime.date(2026, 12, 1))
    cancelado = compra(tienda, nunca, 999, datetime.date(2026, 1, 1))
    cancelado.estado = EstadoPedido.CANCELADO
    cancelado.save()
    p = Proyecto.objects.create(nombre='P')
    Material.objects.create(proyecto=p, componente=a, cantidad=1, situacion=Situacion.INSTALADO)
    Material.objects.create(proyecto=p, componente=b, cantidad=2, situacion=Situacion.ASIGNADO)
    Material.objects.create(proyecto=p, componente=nunca, cantidad=1)
    c = costo(p.materiales.all())
    assert c.por_situacion == {'Instalado': 100, 'Reservado': 600}
    assert c.total == 700
    assert [cm.precio.falta for cm in c.sin_precio] == [NUNCA_COMPRADO]  # Lo cancelado no cuenta
    assert c.semestres == 'precios del 1.er semestre 2024 al 2.º semestre 2026'


def test_pestanas(cliente_admin, tienda, componentes):
    a = componentes[0]
    compra(tienda, a, 1500, datetime.date(2026, 9, 1))
    p = Proyecto.objects.create(nombre='P')
    Material.objects.create(proyecto=p, componente=a, cantidad=2)
    Material.objects.create(proyecto=p, componente=componentes[1], cantidad=1)
    materiales = cliente_admin.get(f'/proyectos/{p.pk}/materiales/').content.decode()
    assert 'id="titulo-costo"' in materiales
    assert '$\xa03.000' in materiales and '$\xa01.500 c/u · 2.º semestre 2026' in materiales
    assert 'Sin compras registradas' in materiales and '1 sin precio' in materiales
    resumen = cliente_admin.get(f'/proyectos/{p.pk}/').content.decode()
    assert 'Costo estimado' in resumen and '$\xa03.000' in resumen


def test_sin_materiales(cliente_admin):
    p = Proyecto.objects.create(nombre='P')
    html = cliente_admin.get(f'/proyectos/{p.pk}/').content.decode()
    assert '<dt>Costo estimado</dt>' in html


def test_consultas_acotadas(cliente_admin, tienda, componentes, django_assert_max_num_queries):
    p = Proyecto.objects.create(nombre='P')
    for c in componentes:
        compra(tienda, c, 100, datetime.date(2026, 1, 1))
        Material.objects.create(proyecto=p, componente=c, cantidad=1)
    # Una sola para los precios de todos; desde la iteración 9, otra para los relacionados; desde
    # la 12, sin portada elegida, otra para su primera foto (D-062).
    with django_assert_max_num_queries(9):
        cliente_admin.get(f'/proyectos/{p.pk}/')
