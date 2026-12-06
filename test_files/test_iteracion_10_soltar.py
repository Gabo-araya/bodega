"""Iteración 10, paso 2: arrastrar y soltar un archivo (static/js/soltar_archivo.js).

El comportamiento se prueba en el navegador (revision_navegador.py, «subir-soltado»); aquí,
que las páginas lo ofrezcan sin romper la CSP.
"""

import pytest

from inventario.models import Categoria, Componente
from proyectos.models import Proyecto

pytestmark = pytest.mark.django_db


def test_la_subida_se_puede_soltar_y_llena_el_titulo(cliente_admin):
    c = Componente.objects.create(nombre='ESP32', categoria=Categoria.objects.first())
    html = cliente_admin.get(f'/inventario/{c.pk}/adjuntos/nuevo/').content.decode()
    assert 'data-soltar="id_titulo"' in html and 'id="id_titulo"' in html
    assert 'js/soltar_archivo.js' in html


def test_la_entrada_rapida_se_puede_soltar_sin_titulo(cliente_admin):
    p = Proyecto.objects.create(nombre='P')
    html = cliente_admin.get(f'/proyectos/{p.pk}/bitacora/').content.decode()
    assert 'data-soltar=""' in html


def test_sin_codigo_en_linea(cliente_admin):
    # El aviso y el estado los crea el script: la página no trae nada en línea.
    c = Componente.objects.create(nombre='ESP32', categoria=Categoria.objects.first())
    html = cliente_admin.get(f'/inventario/{c.pk}/adjuntos/nuevo/').content.decode()
    assert 'ondrop' not in html and 'style=' not in html
