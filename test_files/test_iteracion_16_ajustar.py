"""R3, D-082: «Ajustar» en la columna «Acciones» del inventario."""

from urllib.parse import quote

import pytest

from inventario.models import Categoria, Componente, Existencia, Ubicacion

pytestmark = pytest.mark.django_db


@pytest.fixture
def taller():
    categoria = Categoria.objects.first()
    caja = Ubicacion.objects.create(nombre='Caja')
    cajon = Ubicacion.objects.create(nombre='Cajón')
    esp = Componente.objects.create(nombre='ESP32', categoria=categoria)
    led = Componente.objects.create(nombre='LED', categoria=categoria)
    Componente.objects.create(nombre='Relé', categoria=categoria)  # Sin existencias
    una = Existencia.objects.create(componente=esp, ubicacion=caja, cantidad=5)
    Existencia.objects.create(componente=led, ubicacion=caja, cantidad=10)
    Existencia.objects.create(componente=led, ubicacion=cajon, cantidad=3)
    return {'esp': esp, 'led': led, 'una': una}


def test_una_existencia_va_directo_y_vuelve(cliente_admin, taller):
    html = cliente_admin.get('/inventario/?q=e').content.decode()
    esp, una = taller['esp'], taller['una']
    volver = quote('/inventario/?q=e', safe='/')  # Como el filtro urlencode
    assert (
        f'href="/inventario/{esp.pk}/existencias/{una.pk}/ajustar/?volver={volver}" '
        'aria-label="Ajustar ESP32"><i class="bi bi-plus-slash-minus"'
    ) in html


def test_varias_existencias_van_a_la_ficha(cliente_admin, taller):
    html = cliente_admin.get('/inventario/').content.decode()
    led = taller['led']
    assert f'href="/inventario/{led.pk}/#titulo-existencias" aria-label="Ajustar LED"' in html


def test_sin_existencias_no_hay_ajustar(cliente_admin, taller):
    html = cliente_admin.get('/inventario/').content.decode()
    assert 'aria-label="Editar Relé"' in html and 'aria-label="Ajustar Relé"' not in html


def _url(taller, volver):
    return f'/inventario/{taller["esp"].pk}/existencias/{taller["una"].pk}/ajustar/?volver={volver}'


def test_ajustar_vuelve_a_la_lista(cliente_admin, taller):
    url = _url(taller, quote('/inventario/?q=e', safe=''))
    assert 'href="/inventario/?q=e">Cancelar</a>' in cliente_admin.get(url).content.decode()
    datos = {'sentido': 'salen', 'cantidad': 2, 'motivo': 'usado', 'nota': ''}
    r = cliente_admin.post(url, datos)
    assert r.status_code == 302 and r.url == '/inventario/?q=e'
    taller['una'].refresh_from_db()
    assert taller['una'].cantidad == 3


def test_volver_a_otro_sitio_se_ignora(cliente_admin, taller):
    url = _url(taller, quote('https://otro.example/', safe=''))
    datos = {'sentido': 'salen', 'cantidad': 1, 'motivo': 'usado', 'nota': ''}
    r = cliente_admin.post(url, datos)
    assert r.url == f'/inventario/{taller["esp"].pk}/#titulo-existencias'


def test_sin_volver_sigue_igual(cliente_admin, taller):
    url = f'/inventario/{taller["esp"].pk}/existencias/{taller["una"].pk}/ajustar/'
    html = cliente_admin.get(url).content.decode()
    assert f'href="/inventario/{taller["esp"].pk}/#titulo-existencias">Cancelar</a>' in html
