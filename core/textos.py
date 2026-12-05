"""Markdown a HTML seguro (SEG-2).

El texto lo escribe el usuario, pero puede venir pegado de una página web: se trata como hostil.
Python-Markdown deja pasar HTML crudo, así que el resultado siempre pasa por nh3, con una lista
blanca de etiquetas y atributos. Sin imágenes externas (la CSP las bloquearía de todos modos),
sin `id` (podrían chocar con los de la página) y enlaces solo http, https o mailto.
"""

import re

import markdown
import nh3

# Los títulos del texto empiezan en <h3>: la página ya tiene su <h1> y sus secciones <h2>. Se
# cuenta desde el título más alto que se usó: quien empieza con `###` también obtiene <h3>, sin
# saltos de nivel (WCAG 1.3.1).
NIVEL_TITULOS = 3
TITULO = re.compile(r'<(/?)h([1-6])\b')

ETIQUETAS = {
    'p', 'br', 'hr', 'strong', 'em', 'del', 'sub', 'sup', 'code', 'pre', 'blockquote',
    'ul', 'ol', 'li', 'dl', 'dt', 'dd', 'h2', 'h3', 'h4', 'h5', 'h6', 'a',
    'table', 'thead', 'tbody', 'tr', 'th', 'td',
}  # fmt: skip
ATRIBUTOS = {'a': {'href', 'title'}, 'th': {'scope'}, 'ol': {'start'}}
ESQUEMAS = {'http', 'https', 'mailto'}


def markdown_a_html(texto, nivel=NIVEL_TITULOS):
    """`nivel`: dónde empiezan los títulos del texto (4 si el texto va bajo un <h3> propio)."""
    if not texto:
        return ''
    html = _ajustar_titulos(
        markdown.markdown(texto, extensions=['extra', 'sane_lists'], output_format='html'), nivel
    )
    return nh3.clean(
        html,
        tags=ETIQUETAS,
        attributes=ATRIBUTOS,
        url_schemes=ESQUEMAS,
        link_rel='noopener noreferrer nofollow',
    )


def _ajustar_titulos(html, nivel=NIVEL_TITULOS):
    """Corre todos los títulos para que el más alto quede en `nivel` (máximo <h6>).

    El código de un bloque llega escapado (&lt;h1&gt;): no lo toca.
    """
    niveles = [int(n) for _, n in TITULO.findall(html)]
    if not niveles:
        return html
    desplazamiento = nivel - min(niveles)
    return TITULO.sub(lambda m: f'<{m[1]}h{min(int(m[2]) + desplazamiento, 6)}', html)
