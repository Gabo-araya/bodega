"""Iteración 12, paso 6: leer los adjuntos Markdown formateados (D-061)."""

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from archivos import views
from archivos.servicios import crear_adjunto
from inventario.models import Categoria, Componente, Ubicacion
from proyectos.models import Proyecto

pytestmark = pytest.mark.django_db

TEXTO = (
    '# Montaje\n\nUsar **3,3 V**.\n\n'
    '```python\nprint("hola")\n```\n\n'
    '```mermaid\ngraph TD; A-->B\n```\n\n'
    '<script>alert(1)</script>\n\n'
    '[malo](javascript:alert(1)) <img src=x onerror=alert(1)>\n'
).encode()


def md(texto=TEXTO, nombre='notas.md'):
    return SimpleUploadedFile(nombre, texto)


@pytest.fixture
def componente():
    return Componente.objects.create(nombre='ESP32', categoria=Categoria.objects.first())


def test_se_lee_formateado_y_saneado(cliente_admin, componente):
    a = crear_adjunto(md(), componente=componente, titulo='Notas de montaje', tipo='otro')
    r = cliente_admin.get(f'/archivos/{a.pk}/leer/')
    html = r.content.decode()
    assert r.status_code == 200
    assert '<h1 class="h3 mb-0">Notas de montaje</h1>' in html
    assert '<h2>Montaje</h2>' in html and '<strong>3,3 V</strong>' in html  # Bajo el h1
    assert 'class="codigo"' in html  # Código coloreado, como en la explicación
    assert '<pre class="diagrama">' in html  # El bloque queda para diagramas.js
    assert '<script>alert' not in html and 'onerror' not in html and 'javascript:' not in html
    assert f'href="/archivos/{a.pk}/descargar/"' in html
    assert f'href="/inventario/{componente.pk}/#adjuntos"' in html  # Volver
    assert '>ESP32</a>' in html  # Migas: el dueño


@pytest.mark.parametrize('dueno', ['ubicacion', 'proyecto'])
def test_en_otros_duenos(cliente_admin, dueno):
    obj = (
        Ubicacion.objects.create(nombre='Caja')
        if dueno == 'ubicacion'
        else (Proyecto.objects.create(nombre='Riego'))
    )
    a = crear_adjunto(md(), titulo='Notas', tipo='otro', **{dueno: obj})
    assert cliente_admin.get(f'/archivos/{a.pk}/leer/').status_code == 200
    pagina = obj.url_adjuntos() if hasattr(obj, 'url_adjuntos') else obj.get_absolute_url()
    assert f'href="/archivos/{a.pk}/leer/"' in cliente_admin.get(pagina).content.decode()


def test_otros_archivos_no(cliente_admin, componente):
    a = crear_adjunto(md(b'x', 'a.txt'), componente=componente, titulo='Texto', tipo='otro')
    assert cliente_admin.get(f'/archivos/{a.pk}/leer/').status_code == 404
    ficha = cliente_admin.get(f'/inventario/{componente.pk}/').content.decode()
    assert '/leer/' not in ficha and 'Texto <span class="small text-body-secondary">(.txt)' in ficha


def test_muy_grande_solo_se_descarga(cliente_admin, componente, monkeypatch):
    monkeypatch.setattr(views, 'LARGO_LECTURA', 10)
    a = crear_adjunto(md(), componente=componente, titulo='Largo', tipo='otro')
    html = cliente_admin.get(f'/archivos/{a.pk}/leer/').content.decode()
    assert 'demasiado grande' in html and '<h2>Montaje</h2>' not in html


def test_vacio(cliente_admin, componente):
    a = crear_adjunto(md(b'\n'), componente=componente, titulo='Nada', tipo='otro')
    assert 'El archivo está vacío' in cliente_admin.get(f'/archivos/{a.pk}/leer/').content.decode()


def test_exige_sesion(client, componente):
    a = crear_adjunto(md(), componente=componente, titulo='Notas', tipo='otro')
    assert client.get(f'/archivos/{a.pk}/leer/').status_code == 302


def test_compartido_tambien(cliente_admin, componente):
    otro = Componente.objects.create(nombre='C3', categoria=Categoria.objects.first())
    a = crear_adjunto(md(), componente=otro, titulo='Guía', tipo='manual')
    componente.documentos_compartidos.add(a)
    ficha = cliente_admin.get(f'/inventario/{componente.pk}/').content.decode()
    assert f'href="/archivos/{a.pk}/leer/">Guía</a>' in ficha
