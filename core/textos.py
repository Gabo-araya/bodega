"""Markdown a HTML seguro (SEG-2).

El texto lo escribe el usuario, pero puede venir pegado de una página web: se trata como hostil.
Python-Markdown deja pasar HTML crudo, así que el resultado siempre pasa por nh3, con una lista
blanca de etiquetas y atributos. Sin imágenes externas (la CSP las bloquearía de todos modos),
sin `id` (podrían chocar con los de la página) y enlaces solo http, https o mailto.
"""

import markdown
import nh3

# Los títulos del texto empiezan en <h3>: la página ya tiene su <h1> y sus secciones <h2>.
NIVEL_TITULOS = 3

ETIQUETAS = {
    'p', 'br', 'hr', 'strong', 'em', 'del', 'sub', 'sup', 'code', 'pre', 'blockquote',
    'ul', 'ol', 'li', 'dl', 'dt', 'dd', 'h3', 'h4', 'h5', 'h6', 'a',
    'table', 'thead', 'tbody', 'tr', 'th', 'td',
}  # fmt: skip
ATRIBUTOS = {'a': {'href', 'title'}, 'th': {'scope'}, 'ol': {'start'}}
ESQUEMAS = {'http', 'https', 'mailto'}


def markdown_a_html(texto):
    if not texto:
        return ''
    html = markdown.markdown(
        texto,
        extensions=['extra', 'sane_lists', 'toc'],
        extension_configs={'toc': {'baselevel': NIVEL_TITULOS}},
        output_format='html',
    )
    return nh3.clean(
        html,
        tags=ETIQUETAS,
        attributes=ATRIBUTOS,
        url_schemes=ESQUEMAS,
        link_rel='noopener noreferrer nofollow',
    )
