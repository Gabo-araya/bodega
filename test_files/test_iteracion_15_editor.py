"""Iteración 15, paso 1 (D-076): el editor de Markdown común y su vista previa."""

import re

import pytest
from django.test import Client

from inventario.models import Categoria, Componente
from proyectos.models import Proyecto

pytestmark = pytest.mark.django_db


def test_los_campos_de_markdown_llevan_el_editor(cliente_admin):
    c = Componente.objects.create(nombre='ESP32', categoria=Categoria.objects.first())
    p = Proyecto.objects.create(nombre='Riego')
    paginas = {
        f'/inventario/{c.pk}/editar/': ['id_explicacion', 'id_notas'],
        f'/proyectos/{p.pk}/editar/': ['id_descripcion'],
        f'/proyectos/{p.pk}/bitacora/nueva/': ['id_texto'],
        f'/proyectos/{p.pk}/bitacora/': ['id_texto'],  # La entrada rápida
    }
    for url, ids in paginas.items():
        html = cliente_admin.get(url).content.decode()
        assert 'js/editor_markdown.js' in html, url
        for i in ids:
            textarea = re.search(f'<textarea[^>]*id="{i}"[^>]*>', html).group()
            assert 'data-markdown=""' in textarea, (url, i)
            assert 'data-vista-previa="/markdown/vista-previa/"' in textarea, (url, i)
    # Lo que no es Markdown queda como estaba.
    html = cliente_admin.get(f'/proyectos/{p.pk}/bitacora/nueva/').content.decode()
    assert html.count('data-markdown=""') == 1  # Síntoma, causa y solución, no


def test_vista_previa_sanea_y_respeta_el_nivel(cliente_admin):
    r = cliente_admin.post(
        '/markdown/vista-previa/',
        {'texto': '# Hola\n\n**fuerte** <script>alert(1)</script>', 'nivel': '4'},
    )
    html = r.content.decode()
    assert r.status_code == 200 and r['Cache-Control'] == 'no-store'
    assert '<h4' in html and '<strong>fuerte</strong>' in html and '<script' not in html


def test_vista_previa_vacia_y_limites(cliente_admin):
    assert 'Nada que mostrar' in cliente_admin.post('/markdown/vista-previa/').content.decode()
    r = cliente_admin.post('/markdown/vista-previa/', {'texto': 'x' * 100_001})
    assert r.status_code == 413
    r = cliente_admin.post('/markdown/vista-previa/', {'texto': '# a', 'nivel': 'x'})
    assert '<h3' in r.content.decode()
    assert cliente_admin.get('/markdown/vista-previa/').status_code == 405


def test_vista_previa_exige_sesion_y_csrf(admin):
    assert Client().post('/markdown/vista-previa/', {'texto': 'a'}).status_code == 302
    con_csrf = Client(enforce_csrf_checks=True)
    con_csrf.force_login(admin)
    assert con_csrf.post('/markdown/vista-previa/', {'texto': 'a'}).status_code == 403
