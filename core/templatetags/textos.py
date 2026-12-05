from django import template
from django.utils.safestring import mark_safe

from core.textos import NIVEL_TITULOS, markdown_a_html

register = template.Library()


@register.filter
def markdown_seguro(texto, nivel=NIVEL_TITULOS):
    """{{ texto|markdown_seguro }}: Markdown convertido y sanitizado por core.textos.
    {{ texto|markdown_seguro:4 }} si el texto va bajo un <h3> propio."""
    return mark_safe(markdown_a_html(texto, int(nivel)))  # noqa: S308 - nh3 ya sanitizó el HTML
