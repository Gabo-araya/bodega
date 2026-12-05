"""Iteración 6, paso 3: exportar el artículo en .zip (BLG-1, BLG-3, D-030)."""

import io
import json
import zipfile

import pytest
from PIL import Image

from archivos.servicios import crear_adjunto
from core.models import Etiqueta
from core.textos import correr_titulos_markdown, css_del_codigo
from proyectos.models import EntradaBitacora, Proyecto
from test_files.test_iteracion_6_articulo import foto, riego  # noqa: F401 - fixture

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    'texto, nivel, esperado',
    [
        ('# A\n\n## B', 2, '## A\n\n### B'),
        ('### A\n\n#### B', 2, '## A\n\n### B'),
        ('# A', 6, '###### A'),
        ('##### A\n\n###### B', 4, '#### A\n\n##### B'),
        ('```python\n# comentario\n```\n\n# A', 3, '```python\n# comentario\n```\n\n### A'),
        ('~~~\n# x\n```\n# y\n~~~\n# A', 2, '~~~\n# x\n```\n# y\n~~~\n## A'),
        ('#sin espacio no es título', 2, '#sin espacio no es título'),
        ('Sin títulos', 2, 'Sin títulos'),
    ],
)
def test_correr_titulos_markdown(texto, nivel, esperado):
    assert correr_titulos_markdown(texto, nivel) == esperado


def exportar(cliente, p):
    r = cliente.get(f'/proyectos/{p.pk}/articulo/exportar/')
    assert r.status_code == 200
    return r, zipfile.ZipFile(io.BytesIO(b''.join(r.streaming_content)))


def test_el_zip(cliente_admin, riego):  # noqa: F811
    riego.etiquetas.add(Etiqueta.objects.create(nombre='riego'))
    r, z = exportar(cliente_admin, riego)
    assert r['Content-Type'] == 'application/zip'
    assert r['Cache-Control'] == 'no-store'
    assert 'attachment; filename="riego-articulo-' in r['Content-Disposition']
    nombres = sorted(z.namelist())
    portada = f'imagenes/portada-{riego.portada.pk}.png'
    assert nombres[:4] == ['articulo.css', 'articulo.html', 'articulo.md', 'codigo.css']
    assert portada in nombres and len(nombres) == 7  # Portada, montaje y osciloscopio
    assert z.read(portada) == riego.portada.archivo.open('rb').read()
    Image.open(io.BytesIO(z.read(portada))).verify()
    assert z.read('codigo.css').decode() == css_del_codigo()


def test_el_markdown(cliente_admin, riego):  # noqa: F811
    riego.nombre = 'Riego: "el bueno"'
    riego.save()
    md = exportar(cliente_admin, riego)[1].read('articulo.md').decode()
    cabecera, cuerpo = md.split('---\n')[1], md.split('---\n', 2)[2]
    datos = dict(linea.split(': ', 1) for linea in cabecera.strip().splitlines())
    assert json.loads(datos['title']) == 'Riego: "el bueno"'  # JSON: YAML válido
    assert json.loads(datos['summary']) == 'Riega solo' and datos['draft'] == 'true'
    assert json.loads(datos['image']) == f'imagenes/portada-{riego.portada.pk}.png'
    assert '## Idea' in cuerpo  # La descripción empieza en ##
    assert '| ESP32-C3 | 1 | Cerebro |' in cuerpo
    assert '- **Cumplido:** Medir humedad. Con un sensor capacitivo' in cuerpo
    assert (
        cuerpo.index('### Antes')
        < cuerpo.index('### Primer riego')
        < cuerpo.index('## Lo que salió mal')
    )
    assert '**Causa:** La bomba' in cuerpo
    assert '![Caída](imagenes/osciloscopio-' in cuerpo
    for privado in ('Mi clave', 'Mesa desordenada', 'Borrosa', 'Comprar otro', '4321', 'Tienda'):
        assert privado not in md


def test_el_html(cliente_admin, riego):  # noqa: F811
    EntradaBitacora.objects.create(
        proyecto=riego,
        publicable=True,
        tipo='aprendizaje',
        texto='# Código\n\n```arduino\nvoid loop() {}\n```',
    )
    html = exportar(cliente_admin, riego)[1].read('articulo.html').decode()
    assert html.startswith('<!DOCTYPE html>') and '<html lang="es">' in html
    assert '<h1>Riego</h1>' in html and '<h2>Objetivos</h2>' in html
    assert '<h4>Código</h4>' in html  # El texto de una entrada, bajo su <h3>
    assert '<span class="kr">void</span>' in html and 'href="codigo.css"' in html
    assert f'src="imagenes/portada-{riego.portada.pk}.png"' in html
    assert '/archivos/' not in html and '/static/' not in html  # Nada que apunte a Bodega
    assert 'Mi clave' not in html


def test_sin_nada_que_publicar(cliente_admin):
    p = Proyecto.objects.create(nombre='Vacío')
    r = cliente_admin.get(f'/proyectos/{p.pk}/articulo/exportar/', follow=True)
    assert 'Todavía no hay qué publicar' in r.content.decode()
    assert 'Exportar (.zip)' not in r.content.decode()


def test_boton_en_la_vista_previa(cliente_admin, riego):  # noqa: F811
    html = cliente_admin.get(f'/proyectos/{riego.pk}/articulo/').content.decode()
    assert f'href="/proyectos/{riego.pk}/articulo/exportar/"' in html


def test_exige_sesion(client, riego):  # noqa: F811
    assert client.get(f'/proyectos/{riego.pk}/articulo/exportar/').status_code == 302


def test_imagen_grande_pasa_por_disco(cliente_admin, riego, monkeypatch):  # noqa: F811
    monkeypatch.setattr('proyectos.articulo.TAMANO_EN_MEMORIA', 10)
    crear_adjunto(foto(), proyecto=riego, titulo='Otra', texto_alternativo='y', publicable=True)
    assert len(exportar(cliente_admin, riego)[1].namelist()) == 8
