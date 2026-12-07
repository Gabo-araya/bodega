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
