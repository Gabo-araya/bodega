from django import template
from django.utils.safestring import mark_safe

from core.textos import markdown_a_html

register = template.Library()


@register.filter
def markdown_seguro(texto):
    """{{ texto|markdown_seguro }}: Markdown convertido y sanitizado por core.textos."""
    return mark_safe(markdown_a_html(texto))  # noqa: S308 - nh3 ya sanitizó el HTML
