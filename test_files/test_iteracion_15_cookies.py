"""D-077: las cookies de Bodega tienen nombres propios, para no chocar con otro Django en el
mismo equipo (el navegador no separa las cookies por puerto)."""

import pytest
from django.conf import settings

pytestmark = pytest.mark.django_db


def test_la_sesion_dura_30_dias():  # D-079
    assert settings.SESSION_COOKIE_AGE == 30 * 24 * 60 * 60


def test_nombres_propios():
    assert settings.SESSION_COOKIE_NAME == 'bodega_sesion'
    assert settings.CSRF_COOKIE_NAME == 'bodega_csrf'


def test_la_sesion_usa_su_cookie(client, admin):
    client.force_login(admin)
    assert 'bodega_sesion' in client.cookies and 'sessionid' not in client.cookies
    # Una cookie «sessionid» de otra aplicación no cambia nada.
    client.cookies['sessionid'] = 'de-otra-aplicacion'
    assert client.get('/config/').status_code == 200
