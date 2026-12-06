"""Iteración 1: lista de inventario (INV-6) y piezas comunes de las listas."""

import pytest

from core.listas import LARGO_BUSQUEDA, POR_PAGINA
from inventario.models import Categoria, Componente, EstadoExistencia, Existencia, Ubicacion

pytestmark = pytest.mark.django_db

URL = '/inventario/'


@pytest.fixture
def datos():
    estante = Ubicacion.objects.create(nombre='Estante A')
    caja = Ubicacion.objects.create(nombre='Caja 1', padre=estante)
    cajon = Ubicacion.objects.create(nombre='Cajón 2', padre=caja)
    otra = Ubicacion.objects.create(nombre='Estante B')
    esp32 = Categoria.objects.get(nombre='ESP32')
    resistencias = Categoria.objects.get(nombre='Resistencias')
    c3 = Componente.objects.create(nombre='ESP32-C3 SuperMini', modelo='ESP32-C3', categoria=esp32)
    bme = Componente.objects.create(
        nombre='Sensor BME280',
        fabricante='Bosch',
        categoria=Categoria.objects.get(nombre='Temperatura, humedad y presión'),
    )
    r10k = Componente.objects.create(nombre='Resistencia 10k', categoria=resistencias)
    Componente.objects.create(nombre='ESP32 viejo', categoria=esp32, activo=False)
    Existencia.objects.create(componente=c3, ubicacion=cajon, cantidad=3)
    Existencia.objects.create(
        componente=c3, ubicacion=otra, estado=EstadoExistencia.DANADO, cantidad=1
    )
    Existencia.objects.create(componente=bme, ubicacion=otra, cantidad=2)
    Existencia.objects.create(
        componente=r10k, ubicacion=caja, estado=EstadoExistencia.DANADO, cantidad=5
    )
    return {'estante': estante, 'caja': caja, 'otra': otra, 'c3': c3, 'bme': bme, 'r10k': r10k}


def nombres(respuesta):
    return [c.nombre for c in respuesta.context['pagina'].object_list]


def test_lista_exige_sesion(client):
    assert client.get(URL).status_code == 302


def test_lista_muestra_activos_ordenados(cliente_admin, datos):
    respuesta = cliente_admin.get(URL)
    assert respuesta.status_code == 200
    assert nombres(respuesta) == ['ESP32-C3 SuperMini', 'Resistencia 10k', 'Sensor BME280']


def test_lista_muestra_donde_esta_y_cuanto_hay(cliente_admin, datos):
    html = cliente_admin.get(URL).content.decode()
    # Iteración 13: cada ubicación es un enlace a lo que hay ahí.
    oculto = '<span class="visually-hidden">: ver qué hay</span></a>: '
    assert f'Estante A › Caja 1 › Cajón 2{oculto}3</div>' in html
    assert f'Estante B{oculto}1 (dañado)</div>' in html
    assert '4 en total' in html  # 3 disponibles + 1 dañado
    assert 'Sin disponible' in html  # La resistencia: solo dañadas


@pytest.mark.parametrize(
    ('q', 'esperados'),
    [
        ('c3', ['ESP32-C3 SuperMini']),
        ('bosch', ['Sensor BME280']),
        ('ESP32', ['ESP32-C3 SuperMini']),
    ],
)
def test_busqueda(cliente_admin, datos, q, esperados):
    assert nombres(cliente_admin.get(URL, {'q': q})) == esperados


def test_filtro_de_categoria_incluye_subcategorias(cliente_admin, datos):
    micro = Categoria.objects.get(nombre='Microcontroladores')
    assert nombres(cliente_admin.get(URL, {'categoria': micro.pk})) == ['ESP32-C3 SuperMini']


def test_filtro_de_ubicacion_incluye_lo_que_esta_dentro(cliente_admin, datos):
    respuesta = cliente_admin.get(URL, {'ubicacion': datos['estante'].pk})
    assert nombres(respuesta) == ['ESP32-C3 SuperMini', 'Resistencia 10k']
    # La subconsulta no altera las sumas: el C3 sigue con 3 disponibles y 4 en total.
    c3 = respuesta.context['pagina'].object_list[0]
    assert (c3.disponible, c3.total) == (3, 4)


@pytest.mark.parametrize(
    ('stock', 'esperados'),
    [('con', ['ESP32-C3 SuperMini', 'Sensor BME280']), ('sin', ['Resistencia 10k'])],
)
def test_filtro_de_disponible(cliente_admin, datos, stock, esperados):
    assert nombres(cliente_admin.get(URL, {'stock': stock})) == esperados


@pytest.mark.parametrize(
    'parametros',
    [
        {'categoria': 'abc'},
        {'categoria': '999999'},
        {'ubicacion': '-1'},
        {'stock': 'todo'},
        {'q': 'x' * (LARGO_BUSQUEDA + 1)},
        {'pagina': 'mil'},
    ],
    ids=[
        'categoria-texto',
        'categoria-inexistente',
        'ubicacion-negativa',
        'stock',
        'q-largo',
        'pagina',
    ],
)
def test_filtro_invalido_vale_como_no_darlo(cliente_admin, datos, parametros):
    respuesta = cliente_admin.get(URL, parametros)
    assert respuesta.status_code == 200
    assert len(nombres(respuesta)) == 3


def test_paginacion(cliente_admin):
    categoria = Categoria.objects.get(nombre='Resistencias')
    Componente.objects.bulk_create(
        Componente(nombre=f'Resistencia {i:03}', categoria=categoria) for i in range(POR_PAGINA + 5)
    )
    primera = cliente_admin.get(URL)
    assert len(nombres(primera)) == POR_PAGINA
    assert 'página 1 de 2' in primera.content.decode()
    segunda = cliente_admin.get(URL, {'pagina': 2})
    assert len(nombres(segunda)) == 5
    assert cliente_admin.get(URL, {'pagina': 99}).context['pagina'].number == 2


def test_paginacion_conserva_los_filtros(cliente_admin):
    categoria = Categoria.objects.get(nombre='Resistencias')
    Componente.objects.bulk_create(
        Componente(nombre=f'Resistencia {i:03}', categoria=categoria) for i in range(POR_PAGINA + 5)
    )
    html = cliente_admin.get(URL, {'q': 'resis'}).content.decode()
    assert 'href="?q=resis&amp;pagina=2"' in html


def test_htmx_recibe_solo_el_fragmento(cliente_admin, datos):
    respuesta = cliente_admin.get(URL, {'q': 'c3'}, HTTP_HX_REQUEST='true')
    html = respuesta.content.decode()
    assert '<html' not in html
    assert 'ESP32-C3 SuperMini' in html
    assert 'hx-swap-oob="innerHTML:#total-resultados"' in html
    assert 'HX-Request' in respuesta['Vary']


def test_htmx_al_restaurar_el_historial_recibe_la_pagina_completa(cliente_admin, datos):
    respuesta = cliente_admin.get(
        URL, HTTP_HX_REQUEST='true', HTTP_HX_HISTORY_RESTORE_REQUEST='true'
    )
    assert '<html' in respuesta.content.decode()


def test_total_en_region_viva(cliente_admin, datos):
    html = cliente_admin.get(URL).content.decode()
    assert '<p id="total-resultados" role="status"' in html
    assert '3 componentes' in html


def test_inventario_vacio_invita_a_agregar(cliente_admin):
    html = cliente_admin.get(URL).content.decode()
    assert 'Todavía no hay componentes' in html


def test_sin_coincidencias(cliente_admin, datos):
    html = cliente_admin.get(URL, {'q': 'nada-parecido'}).content.decode()
    assert 'Ningún componente coincide' in html


def test_cantidad_de_consultas_no_crece_con_las_filas(
    cliente_admin, datos, django_assert_max_num_queries
):
    categoria = Categoria.objects.get(nombre='Resistencias')
    for i in range(20):
        c = Componente.objects.create(nombre=f'Resistencia {i}', categoria=categoria)
        Existencia.objects.create(componente=c, ubicacion=datos['caja'], cantidad=i + 1)
    with django_assert_max_num_queries(15):
        cliente_admin.get(URL)


def test_menu_ya_no_es_provisional(cliente_admin):
    html = cliente_admin.get('/').content.decode()
    assert 'En preparación: iteración 1' not in html


def test_orden_de_arbol():
    opciones = dict(Categoria.en_orden_de_arbol())
    ruta = opciones[Categoria.objects.get(nombre='ESP32').pk]
    assert ruta == 'Microcontroladores › ESP32'
    primeras = [r for _, r in Categoria.en_orden_de_arbol()[:3]]
    assert primeras == [
        'Microcontroladores',
        'Microcontroladores › Arduino (AVR)',
        'Microcontroladores › ESP32',
    ]
