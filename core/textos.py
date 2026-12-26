"""Markdown a HTML seguro (SEG-2).

El texto lo escribe el usuario, pero puede venir pegado de una página web: se trata como hostil.
Python-Markdown deja pasar HTML crudo, así que el resultado siempre pasa por nh3, con una lista
blanca de etiquetas y atributos. Sin imágenes externas (la CSP las bloquearía de todos modos),
sin `id` (podrían chocar con los de la página) y enlaces solo http, https o mailto.

Los bloques de código con lenguaje (```arduino) se colorean en el servidor con Pygments (BIT-6,
D-034). nh3 solo deja pasar las clases que genera Pygments: nunca una clase cualquiera (por
ejemplo, de Bootstrap) escrita a mano en el texto.

Los bloques ```mermaid (DOC-4, D-041) salen como <pre class="diagrama">, con el código escapado:
static/js/diagramas.js los dibuja en el navegador; sin JavaScript se ven como código.
"""

import html as html_
import re

import markdown
import nh3
from markdown.extensions import Extension
from markdown.preprocessors import Preprocessor
from pygments.formatters import HtmlFormatter
from pygments.style import Style
from pygments.token import (
    STANDARD_TYPES,
    Comment,
    Error,
    Generic,
    Keyword,
    Name,
    Number,
    Operator,
    String,
    Token,
)

# Los títulos del texto empiezan en <h3>: la página ya tiene su <h1> y sus secciones <h2>. Se
# cuenta desde el título más alto que se usó: quien empieza con `###` también obtiene <h3>, sin
# saltos de nivel (WCAG 1.3.1).
NIVEL_TITULOS = 3
TITULO = re.compile(r'<(/?)h([1-6])\b')
TITULO_MD = re.compile(r'^(#{1,6})(?=\s|$)')  # Título ATX: «## Texto»
CERCA_MD = re.compile(r'^ {0,3}(`{3,}|~{3,})')  # Apertura o cierre de un bloque de código

ETIQUETAS = {
    'p', 'br', 'hr', 'strong', 'em', 'del', 'sub', 'sup', 'code', 'pre', 'blockquote',
    'ul', 'ol', 'li', 'dl', 'dt', 'dd', 'h2', 'h3', 'h4', 'h5', 'h6', 'a',
    'table', 'thead', 'tbody', 'tr', 'th', 'td',
}  # fmt: skip
ATRIBUTOS = {'a': {'href', 'title'}, 'th': {'scope'}, 'ol': {'start'}}
ESQUEMAS = {'http', 'https', 'mailto'}

# BIT-6: el bloque coloreado es <div class="codigo"><pre><code><span class="k">…
CLASE_CODIGO = 'codigo'
CLASE_DIAGRAMA = 'diagrama'
CLASES = {
    'div': {CLASE_CODIGO},
    'span': {c for c in STANDARD_TYPES.values() if c},
    'pre': {CLASE_DIAGRAMA},
}
LENGUAJE_DIAGRAMA = 'mermaid'


class _Diagramas(Preprocessor):
    """Aparta los bloques ```mermaid antes de fenced_code y codehilite (que no conocen el
    lenguaje y lo perderían). No toca los que están dentro de otro bloque de código."""

    def run(self, lineas):
        salida, cerca, diagrama = [], None, None
        for linea in lineas:
            m = CERCA_MD.match(linea)
            if diagrama is not None:
                if (
                    m
                    and m[1][0] == cerca[0]
                    and len(m[1]) >= len(cerca)
                    and not linea.strip()[len(m[1]) :].strip()
                ):
                    codigo = html_.escape('\n'.join(diagrama))
                    marca = self.md.htmlStash.store(
                        f'<pre class="{CLASE_DIAGRAMA}"><code>{codigo}</code></pre>'
                    )
                    salida += ['', marca, '']
                    cerca, diagrama = None, None
                else:
                    diagrama.append(linea)
                continue
            if m and cerca is None:
                cerca = m[1]
                if linea.strip()[len(cerca) :].strip().lower() == LENGUAJE_DIAGRAMA:
                    diagrama = []
                    continue
            elif m and m[1][0] == cerca[0] and len(m[1]) >= len(cerca):
                cerca = None
            salida.append(linea)
        if diagrama is not None:  # Sin cerrar: queda como lo escribió el usuario
            salida += [cerca + LENGUAJE_DIAGRAMA, *diagrama]
        return salida


class Diagramas(Extension):
    def extendMarkdown(self, md):  # noqa: N802 (nombre de Python-Markdown)
        # Después de normalize_whitespace (30), que borraría la marca, y antes de fenced_code (25).
        md.preprocessors.register(_Diagramas(md), 'diagramas', 28)


EXTENSIONES = [Diagramas(), 'extra', 'sane_lists', 'codehilite']
CONFIGURACION = {
    # Sin adivinar: un bloque sin lenguaje queda sin colores, como lo escribió el usuario.
    'codehilite': {'css_class': CLASE_CODIGO, 'guess_lang': False},
}


class EstiloClaro(Style):
    """El código en el tema claro, con los tonos de la paleta (D-084): fondo blanco, palabras
    clave en morado, funciones y tipos en cian oscuro, textos en verde, números en naranja oscuro
    y comentarios en gris. Todos sobre 4,5:1 con el fondo (lo revisa un test)."""

    name = 'bodega-claro'
    background_color = '#ffffff'
    highlight_color = '#f3e5f5'
    styles = {
        Token: '#3c4858',
        Comment: 'italic #5f6770',
        Comment.Preproc: 'noitalic #ad1457',
        Comment.PreprocFile: 'noitalic #256b29',
        Keyword: 'bold #7b1fa2',
        Keyword.Type: 'nobold #006c78',
        Operator: '#7b1fa2',
        Operator.Word: 'bold #7b1fa2',
        Name.Builtin: '#006c78',
        Name.Function: '#006c78',
        Name.Class: 'bold #006c78',
        Name.Decorator: '#ad1457',
        Name.Constant: '#a14a00',
        Name.Tag: 'bold #7b1fa2',
        Name.Attribute: '#006c78',
        String: '#256b29',
        String.Escape: 'bold #a14a00',
        Number: '#a14a00',
        Generic.Deleted: '#c62828',
        Generic.Inserted: '#256b29',
        Generic.Heading: 'bold #3c4858',
        Generic.Subheading: 'bold #7b1fa2',
        Generic.Emph: 'italic',
        Generic.Strong: 'bold',
        Generic.Prompt: 'bold #5f6770',
        Generic.Output: '#5f6770',
        Error: '#c62828',
    }


class EstiloOscuro(Style):
    """El código en el tema oscuro, con los mismos tonos aclarados (D-084) sobre el gris azulado
    de las superficies flotantes. Todos sobre 4,5:1 con el fondo."""

    name = 'bodega-oscuro'
    background_color = '#262d37'
    highlight_color = '#3d2b47'
    styles = {
        Token: '#e8eaed',
        Comment: 'italic #aab2bd',
        Comment.Preproc: 'noitalic #f48fb1',
        Comment.PreprocFile: 'noitalic #81c784',
        Keyword: 'bold #ce93d8',
        Keyword.Type: 'nobold #4dd0e1',
        Operator: '#ce93d8',
        Operator.Word: 'bold #ce93d8',
        Name.Builtin: '#4dd0e1',
        Name.Function: '#4dd0e1',
        Name.Class: 'bold #4dd0e1',
        Name.Decorator: '#f48fb1',
        Name.Constant: '#ffb74d',
        Name.Tag: 'bold #ce93d8',
        Name.Attribute: '#4dd0e1',
        String: '#81c784',
        String.Escape: 'bold #ffb74d',
        Number: '#ffb74d',
        Generic.Deleted: '#ef9a9a',
        Generic.Inserted: '#81c784',
        Generic.Heading: 'bold #e8eaed',
        Generic.Subheading: 'bold #ce93d8',
        Generic.Emph: 'italic',
        Generic.Strong: 'bold',
        Generic.Prompt: 'bold #aab2bd',
        Generic.Output: '#aab2bd',
        Error: '#ef9a9a',
    }


# D-034: cada tema con un estilo propio, de su paleta.
ESTILO_CLARO = EstiloClaro
ESTILO_OSCURO = EstiloOscuro


def markdown_a_html(texto, nivel=NIVEL_TITULOS):
    """`nivel`: dónde empiezan los títulos del texto (4 si el texto va bajo un <h3> propio)."""
    if not texto:
        return ''
    html = _ajustar_titulos(
        markdown.markdown(
            texto,
            extensions=EXTENSIONES,
            extension_configs=CONFIGURACION,
            output_format='html',
        ),
        nivel,
    )
    return nh3.clean(
        html,
        tags=ETIQUETAS | CLASES.keys(),
        attributes=ATRIBUTOS,
        allowed_classes=CLASES,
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


def css_del_codigo():
    """La hoja de estilos del código coloreado: static/css/codigo.css se genera con esto
    (un test revisa que estén al día). Tema claro por defecto; el oscuro, con data-bs-theme."""
    partes = ['/* Generado por core.textos.css_del_codigo(): no editar a mano (D-034). */']
    for estilo, selector in (
        (ESTILO_CLARO, f':root:not([data-bs-theme=dark]) .{CLASE_CODIGO}'),
        (ESTILO_OSCURO, f'[data-bs-theme=dark] .{CLASE_CODIGO}'),
    ):
        formato = HtmlFormatter(style=estilo)
        partes += formato.get_background_style_defs(selector)
        partes += formato.get_token_style_defs(selector)
    return '\n'.join(partes) + '\n'


def correr_titulos_markdown(texto, nivel):
    """Como _ajustar_titulos, pero sobre el Markdown mismo (para exportarlo): el título más alto
    del texto queda en `nivel` (máximo ######). Las líneas dentro de un bloque de código no se
    tocan: en un script, «# comentario» no es un título."""
    lineas = texto.splitlines()
    titulos, cerca = [], None
    for i, linea in enumerate(lineas):
        if m := CERCA_MD.match(linea):
            marca = m[1]
            if cerca is None:
                cerca = marca
            elif marca[0] == cerca[0] and len(marca) >= len(cerca):
                cerca = None
        elif cerca is None and (m := TITULO_MD.match(linea)):
            titulos.append((i, len(m[1])))
    if not titulos:
        return texto
    desplazamiento = nivel - min(n for _, n in titulos)
    for i, n in titulos:
        lineas[i] = '#' * min(n + desplazamiento, 6) + lineas[i][n:]
    return '\n'.join(lineas)
