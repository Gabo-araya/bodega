"""Iteración 5, paso 3: todas las bitácoras (BIT-8, D-028)."""

import re

import pytest

from proyectos.models import EntradaBitacora, Proyecto

pytestmark = pytest.mark.django_db


@pytest.fixture
def entradas():
    riego = Proyecto.objects.create(nombre='Riego')
    estacion = Proyecto.objects.create(nombre='Estación')
    Proyecto.objects.create(nombre='Sin bitácora')
    return {
        'brownout': EntradaBitacora.objects.create(
            proyecto=riego, tipo='error', titulo='Brownout', texto='x', causa='Fuente compartida',
            publicable=True,
        ),
        'riego': EntradaBitacora.objects.create(
            proyecto=riego, tipo='avance', texto='Primer riego'
        ),
        'i2c': EntradaBitacora.objects.create(
            proyecto=estacion, tipo='error', texto='El BME280 no responde por I2C'
        ),
    }  # fmt: skip


def resultados(cliente, consulta=''):
    html = cliente.get(f'/bitacora/{consulta}').content.decode()
    return re.findall(r'class="enlace-tactil" href="[^"]+">([^<]+)</a>', html)


def test_en_el_menu(cliente_admin):
    html = cliente_admin.get('/bitacora/').content.decode()
    assert 'aria-current="page"' in html and 'href="/bitacora/"' in html


def test_todas_y_filtros(cliente_admin, entradas):
    assert sorted(resultados(cliente_admin)) == sorted(
        ['Brownout', 'Primer riego', 'El BME280 no responde por I2C']
    )
    assert sorted(resultados(cliente_admin, '?tipo=error')) == [
        'Brownout',
        'El BME280 no responde por I2C',
    ]  # "todos mis errores"
    riego = entradas['riego'].proyecto_id
    assert sorted(resultados(cliente_admin, f'?proyecto={riego}')) == ['Brownout', 'Primer riego']
    assert resultados(cliente_admin, '?publicable=si') == ['Brownout']
    assert 'Brownout' not in resultados(cliente_admin, '?publicable=no')
    assert resultados(cliente_admin, '?q=compartida') == ['Brownout']  # Busca también en la causa


def test_valores_invalidos_se_ignoran(cliente_admin, entradas):
    assert len(resultados(cliente_admin, '?tipo=x&proyecto=abc&publicable=quizas')) == 3


def test_solo_proyectos_con_bitacora_en_el_filtro(cliente_admin, entradas):
    html = cliente_admin.get('/bitacora/').content.decode()
    assert '>Estación</option>' in html and 'Sin bitácora' not in html


def test_sin_entradas_y_sin_resultados(cliente_admin, entradas):
    assert 'Ninguna entrada coincide' in cliente_admin.get('/bitacora/?q=zzz').content.decode()
    EntradaBitacora.objects.all().delete()
    assert 'Todavía no hay entradas' in cliente_admin.get('/bitacora/').content.decode()


def test_htmx_devuelve_fragmento(cliente_admin, entradas):
    r = cliente_admin.get('/bitacora/?tipo=error', HTTP_HX_REQUEST='true')
    html = r.content.decode()
    assert '<html' not in html and 'Brownout' in html and 'hx-swap-oob' in html


def test_consultas_acotadas(cliente_admin, entradas, django_assert_max_num_queries):
    with django_assert_max_num_queries(6):
        cliente_admin.get('/bitacora/')


def test_exige_sesion(client):
    assert client.get('/bitacora/').status_code == 302
