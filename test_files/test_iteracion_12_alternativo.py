"""Iteración 12, paso 4: el texto alternativo se completa con el título (D-064)."""

import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from archivos.models import Adjunto
from inventario.models import Categoria, Componente, Ubicacion
from proyectos.models import Proyecto

pytestmark = pytest.mark.django_db


def png():
    datos = io.BytesIO()
    Image.new('RGB', (20, 10), 'red').save(datos, format='PNG')
    return SimpleUploadedFile('f.png', datos.getvalue())


def pdf():
    return SimpleUploadedFile('d.pdf', b'%PDF-1.4\n%%EOF')


@pytest.fixture
def urls():
    c = Componente.objects.create(nombre='ESP32', categoria=Categoria.objects.first())
    u = Ubicacion.objects.create(nombre='Caja')
    p = Proyecto.objects.create(nombre='Riego')
    return [
        f'/inventario/{c.pk}/adjuntos/nuevo/',
        f'/inventario/ubicaciones/{u.pk}/adjuntos/nuevo/',
        f'/proyectos/{p.pk}/adjuntos/nuevo/',
    ]


def test_el_campo_copia_el_titulo_en_cada_formulario(cliente_admin, urls):
    for url in urls:
        html = cliente_admin.get(url).content.decode()
        assert 'data-alternativo-de="id_titulo"' in html, url
        assert 'Se completa con el título' in html


@pytest.mark.parametrize('i', [0, 1, 2])
def test_sin_javascript_toma_el_titulo(cliente_admin, urls, i):
    datos = {'archivo': png(), 'titulo': 'Caja abierta', 'tipo': 'foto'}
    assert cliente_admin.post(urls[i], datos).status_code == 302
    assert Adjunto.objects.get().texto_alternativo == 'Caja abierta'


def test_el_escrito_se_respeta(cliente_admin, urls):
    datos = {
        'archivo': png(),
        'titulo': 'Caja',
        'tipo': 'foto',
        'texto_alternativo': 'Caja azul con separadores',
    }
    cliente_admin.post(urls[0], datos)
    assert Adjunto.objects.get().texto_alternativo == 'Caja azul con separadores'


def test_un_documento_no_lo_recibe(cliente_admin, urls):
    cliente_admin.post(urls[0], {'archivo': pdf(), 'titulo': 'Hoja', 'tipo': 'datasheet'})
    assert Adjunto.objects.get().texto_alternativo == ''


def test_al_editar_se_sigue_exigiendo(cliente_admin, urls):
    cliente_admin.post(urls[0], {'archivo': png(), 'titulo': 'Caja', 'tipo': 'foto'})
    a = Adjunto.objects.get()
    r = cliente_admin.post(
        f'/archivos/{a.pk}/editar/', {'titulo': 'Caja', 'tipo': 'foto', 'texto_alternativo': ''}
    )
    assert r.status_code == 200 and 'necesitan un texto alternativo' in r.content.decode()


def test_entrada_rapida_sin_texto_alternativo(cliente_admin):
    p = Proyecto.objects.create(nombre='Riego')
    datos = {'tipo': 'nota', 'texto': 'La bomba arranca con 5 V', 'archivo': png()}
    assert cliente_admin.post(f'/proyectos/{p.pk}/bitacora/', datos).status_code == 302
    foto = Adjunto.objects.get()
    assert foto.texto_alternativo == foto.titulo and 'La bomba arranca' in foto.texto_alternativo
