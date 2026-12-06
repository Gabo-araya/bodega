"""Iteración 13, paso 1: tokens de agentes y su historial (D-069)."""

import pytest
from django.contrib.auth import get_user_model

from agentes.models import PREFIJO, AccionAgente, Permiso, TokenAgente, huella

pytestmark = pytest.mark.django_db
URL = '/config/agentes/'


def test_crear_guarda_solo_la_huella(admin):
    token, secreto = TokenAgente.crear('Claude en el M720q', Permiso.LECTURA, admin)
    assert secreto.startswith(PREFIJO) and len(secreto) > 40
    assert token.huella == huella(secreto) and secreto not in token.huella
    assert token.prefijo == secreto[:12]
    assert not TokenAgente.objects.filter(huella=secreto).exists()


def test_autenticar_y_revocar(admin):
    token, secreto = TokenAgente.crear('Claude', Permiso.LECTURA, admin)
    assert TokenAgente.autenticar(secreto) == token
    assert TokenAgente.autenticar(secreto + 'x') is None
    assert TokenAgente.autenticar('') is None and TokenAgente.autenticar('otro') is None
    token.revocar()
    assert TokenAgente.autenticar(secreto) is None and not token.activo


def test_la_pagina_crea_y_muestra_el_secreto_una_vez(cliente_admin):
    r = cliente_admin.post(URL, {'nombre': 'Claude en el M720q', 'permiso': 'lectura'})
    html = r.content.decode()
    assert r.status_code == 200 and 'no-store' in r['Cache-Control']
    token = TokenAgente.objects.get()
    assert f'value="{token.prefijo}' in html and 'Copie el token' in html
    assert token.creado_por.is_staff
    # Al volver, ya no se ve.
    despues = cliente_admin.get(URL).content.decode()
    assert 'Copie el token' not in despues and f'{token.prefijo}…' in despues


def test_nombre_obligatorio(cliente_admin):
    r = cliente_admin.post(URL, {'nombre': '', 'permiso': 'lectura'})
    assert 'href="#id_nombre"' in r.content.decode() and not TokenAgente.objects.exists()


def test_revocar_desde_config(cliente_admin, admin):
    token, _ = TokenAgente.crear('Claude', Permiso.LECTURA, admin)
    url = f'{URL}{token.pk}/revocar/'
    assert 'No se puede deshacer' in cliente_admin.get(url).content.decode()
    assert cliente_admin.post(url).status_code == 302
    token.refresh_from_db()
    assert not token.activo
    assert cliente_admin.get(url).status_code == 404  # Ya revocado


def test_historial_con_filtros(cliente_admin, admin):
    token, _ = TokenAgente.crear('Claude', Permiso.LECTURA, admin)
    AccionAgente.objects.create(
        token=token,
        herramienta='buscar',
        metodo='GET',
        ruta='/api/v1/buscar/',
        parametros={'q': 'esp32'},
        estado=200,
        resultado='3 resultados',
    )
    AccionAgente.objects.create(
        herramienta='buscar',
        metodo='GET',
        ruta='/api/v1/buscar/',
        estado=401,
        resultado='Token inválido',
    )
    html = cliente_admin.get(f'{URL}historial/').content.decode()
    assert '2 acciones' in html and 'q=esp32' in html and 'Sin token válido' in html
    html = cliente_admin.get(f'{URL}historial/', {'resultado': 'error'}).content.decode()
    assert '1 acción' in html and 'Token inválido' in html
    parcial = cliente_admin.get(
        f'{URL}historial/', {'token': token.pk}, HTTP_HX_REQUEST='true'
    ).content.decode()
    assert '<html' not in parcial and '3 resultados' in parcial


@pytest.mark.parametrize('url', [URL, f'{URL}historial/'])
def test_solo_staff(client, url):
    usuario = get_user_model().objects.create_user('ana', password='x')
    client.force_login(usuario)
    assert client.get(url).status_code == 403
    assert client.post(URL, {'nombre': 'x', 'permiso': 'escritura'}).status_code == 403
    assert not TokenAgente.objects.exists()


def test_config_enlaza_a_agentes(cliente_admin):
    html = cliente_admin.get('/config/').content.decode()
    assert 'href="/config/agentes/"' in html and 'href="/config/agentes/historial/"' in html


def test_el_historial_no_se_borra_desde_el_admin(cliente_admin, admin):
    token, _ = TokenAgente.crear('Claude', Permiso.LECTURA, admin)
    a = AccionAgente.objects.create(
        token=token, herramienta='x', metodo='GET', ruta='/', estado=200
    )
    assert cliente_admin.get(f'/admin/agentes/accionagente/{a.pk}/delete/').status_code == 403
    assert cliente_admin.get(f'/admin/agentes/tokenagente/{token.pk}/delete/').status_code == 403
