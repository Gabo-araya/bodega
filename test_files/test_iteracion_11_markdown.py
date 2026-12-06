"""Iteración 11: subir archivos Markdown a un componente (D-059): texto que solo se descarga."""

import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from archivos.models import Adjunto
from archivos.revision import DESCARGA, ArchivoRechazado, revisar
from inventario.models import Categoria, Componente

pytestmark = pytest.mark.django_db

TEXTO = '# Notas del ESP32\n\n<script>alert(1)</script> y una tabla | a | b |\n'.encode()


def test_se_acepta_como_texto_para_descargar():
    r = revisar(io.BytesIO(TEXTO), 'notas.MD', len(TEXTO), 10_000)
    assert (r.forma, r.extension, r.tipo_contenido) == (DESCARGA, 'md', 'text/plain; charset=utf-8')


def test_binario_disfrazado_de_md():
    with pytest.raises(ArchivoRechazado):
        revisar(io.BytesIO(b'PK\x03\x04\x00\x00'), 'notas.md', 6, 10_000)


def test_subirlo_a_un_componente(cliente_admin):
    c = Componente.objects.create(nombre='ESP32', categoria=Categoria.objects.first())
    html = cliente_admin.get(f'/inventario/{c.pk}/adjuntos/nuevo/').content.decode()
    assert '.md' in html  # En el «accept» del campo
    datos = {'archivo': SimpleUploadedFile('notas.md', TEXTO), 'titulo': 'Notas', 'tipo': 'otro'}
    assert cliente_admin.post(f'/inventario/{c.pk}/adjuntos/nuevo/', datos).status_code == 302
    a = Adjunto.objects.get()
    assert (a.componente, a.forma, a.extension) == (c, DESCARGA, 'md')
    # Se entrega siempre como descarga y como texto: el HTML de adentro nunca se ejecuta.
    r = cliente_admin.get(f'/archivos/{a.pk}/')
    assert r['Content-Type'] == 'text/plain; charset=utf-8'
    assert r['Content-Disposition'].startswith('attachment;')
    ficha = cliente_admin.get(f'/inventario/{c.pk}/').content.decode()
    # Iteración 12 (D-061): el título lleva a leerlo formateado.
    assert f'<a class="enlace-tactil" href="/archivos/{a.pk}/leer/">Notas</a>' in ficha
    assert '<span class="small text-body-secondary">(Markdown)</span>' in ficha
