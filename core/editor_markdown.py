"""Editor de Markdown común (iteración 15, D-076): el widget y la vista previa.

`EditorMarkdown` es un Textarea con lo que necesita static/js/editor_markdown.js: una barra de
formato (negrita, cursiva, título, listas, enlace, código, tabla) y una vista previa que arma el
servidor con el mismo Markdown saneado de las páginas (core.textos.markdown_a_html). Sin
JavaScript queda el área de texto de siempre. Lo usan todos los campos que se muestran como
Markdown: explicación y notas de un componente, descripción de un proyecto, texto de una entrada
de bitácora y las notas de la ayuda.
"""

from django import forms
from django.http import HttpResponse
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST

from core.textos import NIVEL_TITULOS, markdown_a_html

LARGO_MAXIMO = 100_000  # Caracteres: la vista previa no es para textos sin fin


class EditorMarkdown(forms.Textarea):
    """`nivel`: dónde empiezan los títulos donde se muestra el texto (como markdown_seguro)."""

    def __init__(self, attrs=None, nivel=NIVEL_TITULOS):
        super().__init__(
            {
                'data-markdown': '',
                'data-vista-previa': reverse_lazy('vista_previa_markdown'),
                'data-nivel': nivel,
                **(attrs or {}),
            }
        )


@require_POST
def vista_previa(request):
    """El HTML saneado de `texto`, para mostrarlo junto al editor. Con sesión y CSRF."""
    texto = request.POST.get('texto', '')
    if len(texto) > LARGO_MAXIMO:
        return HttpResponse('Texto demasiado largo para la vista previa.', status=413)
    try:
        nivel = min(max(int(request.POST.get('nivel', NIVEL_TITULOS)), 1), 6)
    except ValueError:
        nivel = NIVEL_TITULOS
    html = markdown_a_html(texto, nivel) or '<p class="text-body-secondary">Nada que mostrar.</p>'
    respuesta = HttpResponse(html, content_type='text/html; charset=utf-8')
    respuesta['Cache-Control'] = 'no-store'
    return respuesta
