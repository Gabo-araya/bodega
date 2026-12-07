"""Iteración 14, paso 3 (D-074): etiquetas navegables. Su página, renombrar, fusionar y quitar."""

import pytest

from core.models import Etiqueta
from inventario.models import Categoria, Componente
from proyectos.models import Proyecto

pytestmark = pytest.mark.django_db


@pytest.fixture
def datos():
    categoria = Categoria.objects.first()
    esp = Componente.objects.create(nombre='ESP32-C3', categoria=categoria)
    sensor = Componente.objects.create(nombre='BME280', categoria=categoria)
    riego = Proyecto.objects.create(nombre='Riego')
    wifi = Etiqueta.objects.create(nombre='wifi')
    otra = Etiqueta.objects.create(nombre='WiFi 2.4')
    wifi.componentes.add(esp)
    wifi.proyectos.add(riego)
    otra.componentes.add(esp, sensor)
    return {'esp': esp, 'sensor': sensor, 'riego': riego, 'wifi': wifi, 'otra': otra}


def test_lista_con_cuentas(cliente_admin, datos):
    html = cliente_admin.get('/etiquetas/').content.decode()
    assert f'href="/etiquetas/{datos["wifi"].pk}/">wifi</a>' in html
    assert 'aria-label="Editar WiFi 2.4"' in html


def test_pagina_de_una_etiqueta(cliente_admin, datos):
    html = cliente_admin.get(f'/etiquetas/{datos["wifi"].pk}/').content.decode()
    assert '>ESP32-C3</a>' in html and '>Riego</a>' in html and 'BME280' not in html
    assert f'/inventario/?etiqueta={datos["wifi"].pk}' in html
    assert f'/proyectos/?etiqueta={datos["wifi"].pk}' in html


def test_los_chips_llevan_a_su_pagina(cliente_admin, datos):
    chip = f'etiqueta" href="/etiquetas/{datos["wifi"].pk}/">wifi</a>'
    for url in (datos['esp'].get_absolute_url(), '/inventario/', datos['riego'].get_absolute_url()):
        assert chip in cliente_admin.get(url).content.decode(), url


def test_renombrar(cliente_admin, datos):
    r = cliente_admin.post(f'/etiquetas/{datos["wifi"].pk}/editar/', {'nombre': '  Wi-Fi  '})
    assert r.status_code == 302 and r.url == f'/etiquetas/{datos["wifi"].pk}/'
    datos['wifi'].refresh_from_db()
    assert datos['wifi'].nombre == 'Wi-Fi'


@pytest.mark.parametrize(
    ('nombre', 'error'),
    [
        ('wifi 2.4', 'Ya existe «WiFi 2.4». Para juntarlas, use «Fusionar con otra».'),
        ('a, b', 'Sin comas'),
    ],
)
def test_renombrar_rechaza(cliente_admin, datos, nombre, error):
    r = cliente_admin.post(f'/etiquetas/{datos["wifi"].pk}/editar/', {'nombre': nombre})
    assert r.status_code == 200 and error in r.content.decode()
    assert 'Editar «wifi»' in r.content.decode()  # El título no cambia con lo rechazado


def test_fusionar(cliente_admin, datos):
    wifi, otra = datos['wifi'], datos['otra']
    r = cliente_admin.post(f'/etiquetas/{wifi.pk}/fusionar/', {'destino': otra.pk})
    assert r.status_code == 302 and r.url == otra.get_absolute_url()
    assert not Etiqueta.objects.filter(pk=wifi.pk).exists()
    assert set(otra.componentes.all()) == {datos['esp'], datos['sensor']}  # Sin repetir el ESP
    assert list(otra.proyectos.all()) == [datos['riego']]


def test_no_se_fusiona_consigo_misma(cliente_admin, datos):
    wifi = datos['wifi']
    r = cliente_admin.post(f'/etiquetas/{wifi.pk}/fusionar/', {'destino': wifi.pk})
    assert r.status_code == 200 and Etiqueta.objects.filter(pk=wifi.pk).exists()


def test_quitar_avisa_y_no_borra_lo_demas(cliente_admin, datos):
    wifi = datos['wifi']
    html = cliente_admin.get(f'/etiquetas/{wifi.pk}/quitar/').content.decode()
    assert 'La llevan 1 componente y 1 proyecto: no se borran' in html
    r = cliente_admin.post(f'/etiquetas/{wifi.pk}/quitar/')
    assert r.status_code == 302 and not Etiqueta.objects.filter(pk=wifi.pk).exists()
    assert Componente.objects.filter(pk=datos['esp'].pk).exists()
    assert Proyecto.objects.filter(pk=datos['riego'].pk).exists()


def test_la_busqueda_lleva_a_la_etiqueta(datos):
    from core import busqueda

    (grupo,) = [g for g in busqueda.buscar('wifi 2') if g.titulo == 'Etiquetas']
    assert [r.url for r in grupo.resultados] == [datos['otra'].get_absolute_url()]


def test_exige_sesion_y_post(cliente_admin, datos):
    from django.test import Client

    assert Client().get('/etiquetas/').status_code == 302
    assert cliente_admin.delete(f'/etiquetas/{datos["wifi"].pk}/quitar/').status_code == 405


# Paso 4 (D-075): selector buscable y edición desde la ficha.


def test_el_campo_lleva_el_selector(cliente_admin, datos):
    html = cliente_admin.get(f'/inventario/{datos["esp"].pk}/editar/').content.decode()
    assert 'data-etiquetas=""' in html and 'data-sugerencias="/etiquetas/nombres.json"' in html
    assert 'data-maximo="10"' in html and 'data-largo="40"' in html
    assert 'js/etiquetas.js' in html


def test_nombres_para_el_selector(cliente_admin, datos):
    from django.test import Client

    r = cliente_admin.get('/etiquetas/nombres.json')
    assert sorted(r.json()) == ['WiFi 2.4', 'wifi']
    assert r['Cache-Control'] == 'no-store'
    assert Client().get('/etiquetas/nombres.json').status_code == 302


def test_la_ficha_ofrece_editarlas(cliente_admin, datos):
    html = cliente_admin.get(datos['esp'].get_absolute_url()).content.decode()
    assert 'Editar etiquetas</summary>' in html
    assert f'action="/etiquetas/de/componente/{datos["esp"].pk}/"' in html
    html = cliente_admin.get(datos['sensor'].get_absolute_url()).content.decode()
    assert 'Editar etiquetas</summary>' in html  # Tiene «WiFi 2.4»
    sin = Componente.objects.create(nombre='Sin', categoria=Categoria.objects.first())
    assert (
        'Agregar etiquetas</summary>' in cliente_admin.get(sin.get_absolute_url()).content.decode()
    )
    html = cliente_admin.get(datos['riego'].get_absolute_url()).content.decode()
    assert f'action="/etiquetas/de/proyecto/{datos["riego"].pk}/"' in html


def test_editar_desde_la_ficha(cliente_admin, datos):
    esp = datos['esp']
    r = cliente_admin.post(
        f'/etiquetas/de/componente/{esp.pk}/', {'etiquetas-etiquetas_texto': 'WIFI, sensor nuevo'}
    )
    assert r.status_code == 302 and r.url == f'{esp.get_absolute_url()}#etiquetas'
    # «WIFI» reusa «wifi»; «sensor nuevo» se crea.
    assert sorted(e.nombre for e in esp.etiquetas.all()) == ['sensor nuevo', 'wifi']
    assert Etiqueta.objects.filter(nombre__iexact='wifi').count() == 1
    riego = datos['riego']
    cliente_admin.post(f'/etiquetas/de/proyecto/{riego.pk}/', {'etiquetas-etiquetas_texto': ''})
    assert not riego.etiquetas.exists()


def test_editar_desde_la_ficha_rechaza(cliente_admin, datos):
    esp = datos['esp']
    once = ', '.join(f'e{i}' for i in range(11))
    r = cliente_admin.post(
        f'/etiquetas/de/componente/{esp.pk}/', {'etiquetas-etiquetas_texto': once}, follow=True
    )
    assert 'No se guardaron las etiquetas: Como máximo 10 etiquetas.' in r.content.decode()
    assert sorted(e.nombre for e in esp.etiquetas.all()) == ['WiFi 2.4', 'wifi']
    assert cliente_admin.post('/etiquetas/de/pedido/1/', {}).status_code == 404
    assert cliente_admin.get(f'/etiquetas/de/componente/{esp.pk}/').status_code == 405


# Cierre: el agente de IA usa las etiquetas por su nombre.


@pytest.fixture
def get_api(client, admin):
    from agentes.models import Permiso, TokenAgente

    secreto = TokenAgente.crear('Claude', Permiso.LECTURA, admin)[1]

    def pedir(url, **parametros):
        return client.get(url, parametros, HTTP_AUTHORIZATION=f'Bearer {secreto}')

    return pedir


def test_api_lista_las_etiquetas(get_api, datos):
    r = get_api('/api/v1/etiquetas/').json()
    cuentas = {e['nombre']: (e['componentes'], e['proyectos']) for e in r['etiquetas']}
    assert cuentas == {'wifi': (1, 1), 'WiFi 2.4': (2, 0)}
    assert r['etiquetas'][0]['url'].startswith('http://testserver/etiquetas/')


def test_api_filtra_por_nombre_de_etiqueta(get_api, datos):
    r = get_api('/api/v1/componentes/', etiqueta='WIFI 2.4').json()
    nombres = [c['nombre'] for c in r['componentes']]
    assert sorted(nombres) == ['BME280', 'ESP32-C3']
    proyectos = get_api('/api/v1/proyectos/', etiqueta='wifi').json()['proyectos']
    assert [p['nombre'] for p in proyectos] == ['Riego']
    # Por id, como antes.
    porid = get_api('/api/v1/proyectos/', etiqueta=str(datos['wifi'].pk)).json()['proyectos']
    assert [p['nombre'] for p in porid] == ['Riego']
    r = get_api('/api/v1/componentes/', etiqueta='no existe')
    assert r.status_code == 404 and 'No existe la etiqueta «no existe»' in r.json()['error']
