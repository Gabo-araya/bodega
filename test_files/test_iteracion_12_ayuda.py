"""Iteración 12, paso 9: ayuda, mapa del sitio y la ayuda en el buscador (D-068)."""

import pytest

from core import ayuda, busqueda, mapa
from inventario.models import Ubicacion

pytestmark = pytest.mark.django_db


def test_los_temas_se_leen_en_orden():
    temas = ayuda.temas()
    assert len(temas) >= 8
    assert temas[0].slug == 'primeros-pasos' and temas[0].titulo == 'Primeros pasos'
    assert all(t.titulo and t.resumen and not t.texto.startswith('# ') for t in temas)
    assert not any(t.resumen.startswith(('#', '-')) or '**' in t.resumen for t in temas)
    assert len({t.slug for t in temas}) == len(temas)


def test_indice_y_tema(cliente_admin):
    html = cliente_admin.get('/ayuda/').content.decode()
    for t in ayuda.temas():
        assert f'href="{t.get_absolute_url()}"' in html
    html = cliente_admin.get('/ayuda/inventario/').content.decode()
    assert '<h1 id="titulo-tema" class="h3 mb-0">Inventario y componentes</h1>' in html
    assert '<h2>La ficha de un componente</h2>' in html  # Markdown bajo el h1
    assert 'aria-current="page">Inventario y componentes</span>' in html
    assert (
        'href="/ayuda/primeros-pasos/"' in html
        and 'href="/ayuda/ubicaciones-y-categorias/"' in html
    )


def test_tema_que_no_existe(cliente_admin):
    assert cliente_admin.get('/ayuda/no-existe/').status_code == 404


def test_los_enlaces_de_la_ayuda_existen(cliente_admin):
    import re

    for t in ayuda.temas():
        for destino in re.findall(r'\]\((/[^)]*)\)', t.texto):
            assert cliente_admin.get(destino).status_code == 200, (t.slug, destino)


def test_mapa_con_todas_sus_paginas(cliente_admin):
    html = cliente_admin.get('/mapa/').content.decode()
    for s in mapa.SECCIONES:
        for p in s.paginas:
            assert f'href="{p.url}"' in html
            assert cliente_admin.get(p.url).status_code == 200, p.ruta
    assert 'Dentro de cada uno' in html


def test_pie_con_ayuda_y_mapa_en_todas(cliente_admin):
    for url in ('/', '/inventario/', '/config/'):
        html = cliente_admin.get(url).content.decode()
        assert '<nav aria-label="Ayuda"' in html and 'href="/ayuda/"' in html
        assert 'href="/mapa/"' in html


def test_el_buscador_busca_en_la_ayuda(cliente_admin):
    grupos = {g.titulo: g for g in busqueda.buscar('estrella')}
    ayuda_ = grupos['Ayuda']
    assert [r.titulo for r in ayuda_.resultados] == ['Fotos y documentos', 'Proyectos y bitácora']
    assert ayuda_.resultados[0].url == '/ayuda/fotos-y-documentos/'
    assert 'estrella' in ayuda_.resultados[0].detalle.lower()
    # Sin tildes ni mayúsculas, como lo demás; el título va primero.
    assert busqueda.buscar('BITACORA')[-1].resultados[0].titulo == 'Proyectos y bitácora'
    html = cliente_admin.get('/buscar/', {'q': 'estrella'}).content.decode()
    assert 'Fotos y documentos</a>' in html


def test_fragmento_sin_marcas():
    (tema, fragmento), *_ = ayuda.buscar('cantidad minima')
    assert 'cantidad mínima' in fragmento and '**' not in fragmento


def test_exigen_sesion(client):
    for url in ('/ayuda/', '/ayuda/inventario/', '/mapa/'):
        assert client.get(url).status_code == 302


def test_migas_de_una_ubicacion_van_al_inventario(cliente_admin):
    caja = Ubicacion.objects.create(nombre='BOX Cables 01')
    html = cliente_admin.get(f'/inventario/ubicaciones/{caja.pk}/').content.decode()
    assert 'href="/inventario/ubicaciones/">Ubicaciones</a>' in html
    assert 'href="/inventario/">Inventario</a>' in html
    assert 'href="/config/ubicaciones/">Ubicaciones</a>' not in html
    subir = cliente_admin.get(f'/inventario/ubicaciones/{caja.pk}/adjuntos/nuevo/').content.decode()
    assert 'href="/inventario/ubicaciones/">Ubicaciones</a>' in subir
    # Las categorías siguen en Config.
    arbol = cliente_admin.get('/config/categorias/nueva/').content.decode()
    assert 'href="/config/categorias/">Categorías</a>' in arbol
