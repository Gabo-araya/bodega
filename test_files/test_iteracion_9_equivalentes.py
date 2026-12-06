"""Iteración 9, paso 2: equivalentes de un componente (CAT-8, D-044)."""

import pytest
from django.db import IntegrityError, transaction

from inventario import equivalentes
from inventario.models import Categoria, Componente, Equivalencia

pytestmark = pytest.mark.django_db


@pytest.fixture
def esp():
    categoria = Categoria.objects.first()
    return {
        n: Componente.objects.create(nombre=n, categoria=categoria)
        for n in ('ESP32 original', 'ESP32 clon', 'Otro clon')
    }


def url(c):
    return f'/inventario/{c.pk}/equivalentes/'


def test_marcar_vale_en_ambos_sentidos(cliente_admin, esp):
    original, clon = esp['ESP32 original'], esp['ESP32 clon']
    r = cliente_admin.post(url(clon), {'equivalente': original.pk, 'nota': 'Mismo pinout'})
    assert r.url == url(clon)
    par = Equivalencia.objects.get()
    assert par.componente_a.pk < par.componente_b.pk  # Ordenado, sin importar desde dónde
    for desde, otro in ((original, clon), (clon, original)):
        html = cliente_admin.get(desde.get_absolute_url()).content.decode()
        assert f'href="{otro.get_absolute_url()}">{otro.nombre}</a>' in html
        assert 'Mismo pinout' in html


def test_sin_cadenas(esp):
    original, clon, otro = esp.values()
    equivalentes.marcar(original, clon)
    equivalentes.marcar(clon, otro)
    assert [e.componente for e in equivalentes.de(original)] == [clon]
    assert {e.componente for e in equivalentes.de(clon)} == {original, otro}


def test_no_ofrece_ni_acepta_el_mismo_ni_uno_ya_marcado(cliente_admin, esp):
    original, clon, _ = esp.values()
    equivalentes.marcar(original, clon)
    html = cliente_admin.get(url(original)).content.decode()
    opciones = html.split('name="equivalente"')[1].split('</select>')[0]
    assert 'Otro clon' in opciones
    assert 'ESP32 clon' not in opciones and 'ESP32 original' not in opciones
    for pk in (original.pk, clon.pk):
        r = cliente_admin.post(url(original), {'equivalente': pk})
        assert r.status_code == 200 and 'Escoja una opción válida' in r.content.decode()
    assert Equivalencia.objects.count() == 1


def test_la_base_tampoco_acepta_duplicados_ni_desordenados(esp):
    original, clon, _ = esp.values()
    a, b = sorted((original.pk, clon.pk))
    Equivalencia.objects.create(componente_a_id=a, componente_b_id=b)
    for x, y in ((a, b), (b, a), (a, a)):
        with pytest.raises(IntegrityError), transaction.atomic():
            Equivalencia.objects.create(componente_a_id=x, componente_b_id=y)


def test_quitar(cliente_admin, esp):
    original, clon, otro = esp.values()
    par = equivalentes.marcar(original, clon)
    # Desde un componente que no es del par: no existe.
    assert cliente_admin.post(f'{url(otro)}{par.pk}/quitar/').status_code == 404
    assert cliente_admin.get(f'{url(clon)}{par.pk}/quitar/').status_code == 405
    r = cliente_admin.post(f'{url(clon)}{par.pk}/quitar/')
    assert r.url == url(clon)
    assert not Equivalencia.objects.exists()


def test_la_ficha_muestra_lo_disponible_y_ofrece_editar(cliente_admin, esp):
    original, clon, _ = esp.values()
    html = cliente_admin.get(original.get_absolute_url()).content.decode()
    assert 'Ninguno marcado' in html and f'href="{url(original)}"' in html
    clon.activo = False
    clon.save()
    equivalentes.marcar(original, clon)
    html = cliente_admin.get(original.get_absolute_url()).content.decode()
    assert '0 disponibles · desactivado' in html


def test_exige_sesion(cliente_admin, esp):
    cliente_admin.logout()
    assert cliente_admin.get(url(esp['ESP32 clon'])).status_code == 302


def test_migas(cliente_admin, esp):
    html = cliente_admin.get(url(esp['ESP32 clon'])).content.decode()
    assert f'<a href="{esp["ESP32 clon"].get_absolute_url()}">ESP32 clon</a>' in html
