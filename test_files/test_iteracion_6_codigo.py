"""Iteración 6, paso 1: código coloreado en el Markdown (BIT-6, D-034)."""

from pathlib import Path

import pytest
from django.conf import settings
from pygments.style import StyleMeta
from pygments.styles import get_style_by_name

from core.textos import ESTILO_CLARO, ESTILO_OSCURO, css_del_codigo, markdown_a_html

ARDUINO = '```arduino\nvoid loop() { digitalWrite(13, HIGH); } // <b>led</b>\n```'


def test_colorea_con_el_lenguaje_indicado():
    html = markdown_a_html(ARDUINO)
    assert html.startswith('<div class="codigo"><pre>')
    assert '<span class="kr">void</span>' in html
    assert '<span class="c1">// &lt;b&gt;led&lt;/b&gt;</span>' in html  # Escapado, no HTML


@pytest.mark.parametrize('texto', ['```\nvoid loop() {}\n```', '```noexiste\nvoid loop() {}\n```'])
def test_sin_lenguaje_no_adivina(texto):
    html = markdown_a_html(texto)
    assert 'class="codigo"' in html and '<span class="k' not in html


@pytest.mark.parametrize(
    'texto, queda',
    [
        ('<span class="position-fixed top-0 k">x</span>', '<span class="k">x</span>'),
        ('<div class="alert alert-danger">x</div>', '>x</div>'),
        ('<p class="d-none">x</p>', '<p>x</p>'),
        ('<span style="color:red" onclick="x()">x</span>', '<span>x</span>'),
    ],
)
def test_solo_pasan_las_clases_de_pygments(texto, queda):
    html = markdown_a_html(texto)
    assert queda in html
    for intruso in ('position-fixed', 'alert', 'd-none', 'style', 'onclick'):
        assert intruso not in html


def test_la_hoja_de_estilos_esta_al_dia():
    """static/css/codigo.css se genera con css_del_codigo(): si cambia Pygments o el estilo,
    hay que regenerarla."""
    assert (Path(settings.BASE_DIR) / 'static/css/codigo.css').read_text() == css_del_codigo()


def _luminancia(color):
    color = color.lstrip('#')
    if len(color) == 3:
        color = ''.join(c * 2 for c in color)

    def canal(c):
        c = int(c, 16) / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (canal(color[i : i + 2]) for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _contraste(a, b):
    claro, oscuro = sorted((_luminancia(a), _luminancia(b)), reverse=True)
    return (claro + 0.05) / (oscuro + 0.05)


@pytest.mark.parametrize('estilo', [ESTILO_CLARO, ESTILO_OSCURO], ids=['claro', 'oscuro'])
def test_colores_con_contraste_aa(estilo):
    """D-034: cada color del estilo alcanza 4,5:1 sobre su fondo (WCAG 1.4.3)."""
    nombre = estilo
    if not isinstance(estilo, StyleMeta):
        estilo = get_style_by_name(estilo)
    for token, d in estilo:
        if d['color']:
            fondo = d['bgcolor'] or estilo.background_color
            assert _contraste(d['color'], fondo) >= 4.5, (nombre, token)


@pytest.mark.django_db
def test_se_ve_en_la_ficha(cliente_admin):
    from inventario.models import Categoria, Componente

    c = Componente.objects.create(
        nombre='ESP32', categoria=Categoria.objects.first(), explicacion=ARDUINO
    )
    html = cliente_admin.get(c.get_absolute_url()).content.decode()
    assert '<span class="kr">void</span>' in html
    assert 'css/codigo.css' in html
