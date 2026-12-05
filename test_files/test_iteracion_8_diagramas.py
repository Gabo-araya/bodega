"""Iteración 8, paso 6: diagramas Mermaid (DOC-4, D-041)."""

import pytest

from core.textos import markdown_a_html

DIAGRAMA = '```mermaid\ngraph TD\n  A[Sensor] --> B<script>alert(1)</script>\n```'


def test_el_bloque_mermaid_sale_como_diagrama_escapado():
    html = markdown_a_html(f'Antes\n\n{DIAGRAMA}\n\nDespués')
    assert '<pre class="diagrama"><code>graph TD\n  A[Sensor] --&gt; B&lt;script&gt;' in html
    assert '<script' not in html
    assert '<p>Antes</p>' in html and '<p>Después</p>' in html
    assert 'class="codigo"' not in html  # No pasa por Pygments


@pytest.mark.parametrize(
    'texto',
    [
        '````markdown\n```mermaid\ngraph\n```\n````',  # Dentro de otro bloque: es código
        '```mermaid\nsin cerrar',  # Sin cierre: queda como lo escribió
        '    ```mermaid\n    graph',  # Bloque indentado: código común
    ],
)
def test_no_es_diagrama(texto):
    assert 'class="diagrama"' not in markdown_a_html(texto)


def test_la_clase_diagrama_no_se_puede_escribir_a_mano_en_otra_etiqueta():
    html = markdown_a_html('<div class="diagrama">x</div> <pre class="diagrama otra">y</pre>')
    assert '<div class="diagrama"' not in html
    assert 'otra' not in html


def test_mayusculas_y_sangria_de_la_cerca():
    assert 'class="diagrama"' in markdown_a_html('  ```Mermaid\ngraph TD\n  ```')


@pytest.mark.django_db
def test_marco_exige_sesion(client):
    assert client.get('/diagramas/marco/').status_code == 302


@pytest.mark.django_db
def test_marco_con_su_propia_csp(cliente_admin):
    r = cliente_admin.get('/diagramas/marco/')
    assert r.status_code == 200
    csp = r['Content-Security-Policy']
    assert "style-src 'self' 'unsafe-inline'" in csp
    assert "frame-ancestors 'self'" in csp
    assert "script-src 'self'" in csp and 'unsafe-eval' not in csp
    assert r['X-Frame-Options'] == 'SAMEORIGIN'
    html = r.content.decode()
    assert 'vendor/mermaid/mermaid.min.js' in html and 'js/diagramas_marco.js' in html
    assert cliente_admin.post('/diagramas/marco/').status_code == 405


@pytest.mark.django_db
def test_las_demas_paginas_siguen_estrictas(cliente_admin):
    r = cliente_admin.get('/')
    assert "'unsafe-inline'" not in r['Content-Security-Policy']
    assert "frame-ancestors 'none'" in r['Content-Security-Policy']
    assert r['X-Frame-Options'] == 'DENY'
    html = r.content.decode()
    assert 'data-marco-diagramas="/diagramas/marco/"' in html
    assert 'js/diagramas.js' in html


def test_el_articulo_exportado_conserva_el_bloque():
    from core.textos import correr_titulos_markdown

    texto = f'# Esquema\n\n{DIAGRAMA}'
    assert DIAGRAMA in correr_titulos_markdown(texto, 4)
