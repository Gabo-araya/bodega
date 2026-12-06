"""Iteración 10, paso 5: registrar dónde y cuándo se publicó el artículo (BLG-5, D-047)."""

import datetime

import pytest
from django.utils import timezone

from proyectos.models import Proyecto

pytestmark = pytest.mark.django_db


@pytest.fixture
def proyecto():
    return Proyecto.objects.create(nombre='Riego', descripcion='Riega solo.')


def url(p):
    return f'/proyectos/{p.pk}/articulo/'


def test_anotar_y_verlo_en_el_resumen(cliente_admin, proyecto):
    datos = {'url_publicacion': 'blog.ejemplo.cl/riego', 'fecha_publicacion': '2026-11-30'}
    respuesta = cliente_admin.post(url(proyecto), datos)
    assert respuesta.status_code == 302 and respuesta.url.endswith('#titulo-publicacion')
    proyecto.refresh_from_db()
    assert proyecto.url_publicacion == 'https://blog.ejemplo.cl/riego'  # Completa el esquema
    assert proyecto.fecha_publicacion == datetime.date(2026, 11, 30)
    articulo = cliente_admin.get(url(proyecto)).content.decode()
    assert 'Publicado el <time datetime="2026-11-30">30 de noviembre de 2026</time>' in articulo
    resumen = cliente_admin.get(f'/proyectos/{proyecto.pk}/').content.decode()
    assert '<dt>Artículo</dt>' in resumen and 'https://blog.ejemplo.cl/riego' in resumen


def test_sin_fecha_es_hoy(cliente_admin, proyecto):
    cliente_admin.post(url(proyecto), {'url_publicacion': 'https://blog.ejemplo.cl/riego'})
    proyecto.refresh_from_db()
    assert proyecto.fecha_publicacion == timezone.localdate()


def test_fecha_sin_direccion(cliente_admin, proyecto):
    respuesta = cliente_admin.post(url(proyecto), {'fecha_publicacion': '2026-11-30'})
    assert respuesta.status_code == 200
    assert 'Falta la dirección del artículo.' in respuesta.content.decode()
    proyecto.refresh_from_db()
    assert proyecto.fecha_publicacion is None


@pytest.mark.parametrize('direccion', ['javascript:alert(1)', 'ftp://ejemplo.cl/a'])
def test_solo_http_y_https(cliente_admin, proyecto, direccion):
    respuesta = cliente_admin.post(url(proyecto), {'url_publicacion': direccion})
    assert respuesta.status_code == 200
    proyecto.refresh_from_db()
    assert proyecto.url_publicacion == ''


def test_quitarla(cliente_admin, proyecto):
    proyecto.url_publicacion = 'https://blog.ejemplo.cl/riego'
    proyecto.fecha_publicacion = datetime.date(2026, 11, 30)
    proyecto.save()
    cliente_admin.post(url(proyecto), {'url_publicacion': '', 'fecha_publicacion': ''})
    proyecto.refresh_from_db()
    assert proyecto.url_publicacion == '' and proyecto.fecha_publicacion is None
    resumen = cliente_admin.get(f'/proyectos/{proyecto.pk}/').content.decode()
    assert '<dt>Artículo</dt>' not in resumen


def test_no_toca_lo_demas(cliente_admin, proyecto):
    cliente_admin.post(url(proyecto), {'url_publicacion': 'https://blog.ejemplo.cl/riego'})
    proyecto.refresh_from_db()
    assert proyecto.nombre == 'Riego' and proyecto.descripcion == 'Riega solo.'


def test_duplicar_no_la_copia(proyecto):
    from proyectos.servicios import duplicar

    proyecto.url_publicacion = 'https://blog.ejemplo.cl/riego'
    proyecto.save()
    assert duplicar(proyecto, 'Riego 2').url_publicacion == ''
