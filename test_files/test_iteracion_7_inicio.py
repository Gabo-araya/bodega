"""Iteración 7, paso 4: inicio (BUS-2) y menú plegable en el celular (D-035)."""

import pytest

from compras.models import EstadoPedido, LineaPedido, Pedido, Tienda
from core import inicio
from inventario.models import Categoria, Componente, Existencia, Ubicacion
from proyectos.models import EntradaBitacora, EstadoProyecto, Material, Proyecto, Situacion
from proyectos.servicios import armables

pytestmark = pytest.mark.django_db


@pytest.fixture
def taller():
    categoria = Categoria.objects.first()
    caja = Ubicacion.objects.create(nombre='Caja')
    led = Componente.objects.create(nombre='LED rojo', categoria=categoria, cantidad_minima=5)
    esp = Componente.objects.create(nombre='ESP32', categoria=categoria, cantidad_minima=1)
    Existencia.objects.create(componente=led, ubicacion=caja, cantidad=3)
    Existencia.objects.create(componente=esp, ubicacion=caja, cantidad=1)

    def proyecto(nombre, estado, *materiales):
        p = Proyecto.objects.create(nombre=nombre, estado=estado)
        for componente, cantidad, situacion in materiales:
            Material.objects.create(
                proyecto=p, componente=componente, cantidad=cantidad, situacion=situacion
            )
        return p

    c = Situacion.CONSIDERADO
    return {
        'led': led,
        'esp': esp,
        'alcanza': proyecto('Luz', EstadoProyecto.IDEA, (led, 3, c), (esp, 1, c)),
        'falta': proyecto('Matriz', EstadoProyecto.PLANIFICACION, (led, 4, c)),
        'vacio': proyecto('Sin materiales', EstadoProyecto.IDEA),
        'en_curso': proyecto('Riego', EstadoProyecto.EN_CURSO, (led, 1, c)),
        'reservado': proyecto('Reloj', EstadoProyecto.IDEA, (esp, 1, Situacion.ASIGNADO)),
    }


def test_armables(taller):
    # «Reloj» reservó el ESP32: «Luz» ya no lo tiene disponible.
    # «Matriz» necesita 4 LED y hay 3; «Sin materiales» no tiene qué revisar.
    assert [p.nombre for p in armables(Proyecto.objects.prefetch_related('materiales'))] == [
        'Reloj',
        'Riego',
    ]
    taller['reservado'].delete()
    candidatos = Proyecto.objects.filter(estado__in=['idea', 'planificacion'])
    assert [p.nombre for p in armables(candidatos.prefetch_related('materiales'))] == ['Luz']


def test_resumen(taller):
    tienda = Tienda.objects.create(nombre='Tienda XQ')
    en_camino = Pedido.objects.create(tienda=tienda, estado=EstadoPedido.EN_CAMINO)
    LineaPedido.objects.create(
        pedido=en_camino, componente=taller['led'], cantidad=1, precio_unitario=1
    )
    Pedido.objects.create(tienda=tienda, estado=EstadoPedido.RECIBIDO)
    EntradaBitacora.objects.create(proyecto=taller['en_curso'], titulo='Primera', texto='x')

    r = inicio.resumen()
    assert [p.nombre for p in r['en_curso']['lista']] == ['Riego']
    assert [p.nombre for p in r['armables']] == ['Reloj']
    assert [str(e) for e in r['entradas']['lista']] == ['Primera']
    assert r['por_recibir']['lista'] == [en_camino] and r['por_recibir']['lista'][0].num_lineas == 1
    # LED: 3 disponibles, mínimo 5. ESP32: 1 en buen estado, pero reservado: 0 < 1.
    assert [c.nombre for c in r['bajo_minimo']['lista']] == ['ESP32', 'LED rojo']


def test_limite_y_hay_mas():
    for i in range(inicio.LIMITE + 1):
        Proyecto.objects.create(nombre=f'P{i}', estado=EstadoProyecto.EN_CURSO)
    en_curso = inicio.resumen()['en_curso']
    assert len(en_curso['lista']) == inicio.LIMITE and en_curso['hay_mas']


def test_pagina(cliente_admin, taller):
    html = cliente_admin.get('/').content.decode()
    for esperado in (
        'Proyectos en curso',
        f'href="{taller["en_curso"].get_absolute_url()}"',
        f'href="/proyectos/{taller["reservado"].pk}/materiales/"',
        'Nada por recibir.',
        '0 disponibles, mínimo 1',
        'href="/inventario/?stock=pocos"',
        'href="/pedidos/?estado=pendientes"',
        'href="/proyectos/?estado=en_curso"',
        'Descargar la base (SQLite)',
    ):
        assert esperado in html, esperado


def test_pagina_vacia(cliente_admin):
    html = cliente_admin.get('/').content.decode()
    assert 'Ningún proyecto en curso.' in html and 'Todavía no hay entradas.' in html
    assert 'Ningún componente bajo su mínimo.' in html


def test_consultas_acotadas(cliente_admin, taller, django_assert_max_num_queries):
    with django_assert_max_num_queries(10):  # Sesión, usuario y unas pocas por sección
        cliente_admin.get('/')


def test_menu_plegable_en_el_celular(cliente_admin):
    html = cliente_admin.get('/bitacora/').content.decode()
    assert '<details class="menu-movil d-md-none w-100">' in html
    assert 'Menú: Bitácora' in html
    assert html.count('aria-label="Menú principal"') == 2  # Uno se oculta según el ancho


def test_sin_comentarios_a_la_vista(cliente_admin):
    """Un {# … #} de varias líneas no es comentario en Django: se mostraría como texto."""
    html = cliente_admin.get('/').content.decode()
    assert '{#' not in html and '{%' not in html
