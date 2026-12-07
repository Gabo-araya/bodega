"""Iteración 12, paso 7: las imágenes se abren en un visor sobre la página (P9)."""

import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from archivos.servicios import crear_adjunto
from inventario.models import Categoria, Componente

pytestmark = pytest.mark.django_db


def png():
    datos = io.BytesIO()
    Image.new('RGB', (20, 10), 'red').save(datos, format='PNG')
    return SimpleUploadedFile('f.png', datos.getvalue())


def pdf():
    return SimpleUploadedFile('d.pdf', b'%PDF-1.4\n%%EOF')


def test_las_imagenes_van_al_visor_y_los_documentos_no(cliente_admin):
    c = Componente.objects.create(nombre='ESP32', categoria=Categoria.objects.first())
    foto = crear_adjunto(png(), componente=c, titulo='Vista', texto_alternativo='Placa')
    hoja = crear_adjunto(pdf(), componente=c, titulo='Hoja', tipo='datasheet')
    html = cliente_admin.get(f'/inventario/{c.pk}/').content.decode()
    assert (
        f'<a href="/archivos/{foto.pk}/" data-visor="Vista" '
        f'data-visor-estrella="estrella-{foto.pk}"><img'  # Iteración 13: la estrella en el visor
    ) in html
    assert f'href="/archivos/{hoja.pk}/">Hoja</a>' in html  # El PDF, como antes
    # La galería y, desde la iteración 14, la foto principal junto al nombre; el PDF no.
    assert html.count('data-visor="') == 2


def test_el_visor_esta_en_las_paginas(cliente_admin):
    html = cliente_admin.get('/').content.decode()
    assert '<dialog id="visor-imagen" class="dialogo visor" aria-labelledby="visor-titulo">' in html
    assert 'target="_blank" rel="noopener" data-visor-abrir' in html
    assert 'js/visor.js' in html


def test_el_titulo_se_escapa(cliente_admin):
    c = Componente.objects.create(nombre='ESP32', categoria=Categoria.objects.first())
    crear_adjunto(png(), componente=c, titulo='"><script>x</script>', texto_alternativo='x')
    html = cliente_admin.get(f'/inventario/{c.pk}/').content.decode()
    assert 'data-visor="&quot;&gt;&lt;script&gt;x&lt;/script&gt;"' in html
