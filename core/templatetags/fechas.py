from django import template

from core.fechas import etiqueta_time

register = template.Library()


def _corta(estilo):
    if estilo not in ('', 'corta'):
        raise template.TemplateSyntaxError(
            f'Estilo de fecha desconocido: {estilo!r} (solo «corta»).'
        )
    return estilo == 'corta'


@register.filter
def fecha(valor, estilo=''):
    """{{ x|fecha }}: «6 de diciembre de 2026» (fichas);
    {{ x|fecha:'corta' }}: «6 dic 2026» (listas). Sale dentro de <time datetime>."""
    return etiqueta_time(valor, corta=_corta(estilo))


@register.filter
def fecha_hora(valor, estilo=''):
    """Como `fecha`, con «, 14:30»."""
    return etiqueta_time(valor, corta=_corta(estilo), hora=True)
