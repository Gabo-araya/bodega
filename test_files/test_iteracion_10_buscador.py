"""Iteración 10, paso 3: buscar al escribir en las listas largas (D-050).

El comportamiento se prueba en el navegador (revision_navegador.py, «buscador-abierto»); aquí,
qué campos lo ofrecen.
"""

import re

import pytest

from compras.models import Pedido, Tienda
from inventario.models import Categoria, Componente
from proyectos.models import Proyecto

pytestmark = pytest.mark.django_db


def buscables(html):
    """Los name de los <select> que se buscan al escribir."""
    return [
        re.search(r'name="([^"]+)"', s).group(1)
        for s in re.findall(r'<select[^>]*>', html)
        if 'data-buscable' in s
    ]


def test_componente_categoria_y_ubicaciones(cliente_admin):
    html = cliente_admin.get('/inventario/nuevo/').content.decode()
    nombres = buscables(html)
    assert nombres[0] == 'categoria'
    assert nombres[1:] and all(n.endswith('-ubicacion') for n in nombres[1:])
    assert 'js/buscador.js' in html


def test_lineas_de_pedido_y_materiales(cliente_admin):
    Componente.objects.create(nombre='ESP32', categoria=Categoria.objects.first())
    pedido = buscables(cliente_admin.get('/pedidos/nuevo/').content.decode())
    assert pedido and all(n.endswith('-componente') for n in pedido)  # La tienda, no
    p = Proyecto.objects.create(nombre='P')
    html = cliente_admin.get(f'/proyectos/{p.pk}/materiales/editar/').content.decode()
    assert buscables(html) and all(n.endswith('-componente') for n in buscables(html))


def test_recibir_un_pedido(cliente_admin):
    from compras.models import LineaPedido

    c = Componente.objects.create(nombre='ESP32', categoria=Categoria.objects.first())
    pedido = Pedido.objects.create(tienda=Tienda.objects.create(nombre='T'))
    LineaPedido.objects.create(pedido=pedido, componente=c, cantidad=1, precio_unitario=1)
    html = cliente_admin.get(f'/pedidos/{pedido.pk}/recibir/').content.decode()
    assert buscables(html) == [f'linea-{pedido.lineas.get().pk}-ubicacion']


def test_los_filtros_no_cambian(cliente_admin):
    # Los filtros de las listas se aplican al cambiar (HTMX): siguen siendo listas comunes.
    assert buscables(cliente_admin.get('/inventario/').content.decode()) == []
