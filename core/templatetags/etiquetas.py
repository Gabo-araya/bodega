"""D-075: `{% editar_etiquetas objeto %}`, el formulario para cambiar solo las etiquetas de un
componente o un proyecto desde su ficha (core/etiquetas.editar_de)."""

from django import template
from django.urls import reverse

from core.etiquetas import formulario_etiquetas_de

register = template.Library()


@register.inclusion_tag('parciales/editar_etiquetas.html', takes_context=True)
def editar_etiquetas(context, objeto):
    tipo = type(objeto)._meta.model_name
    return {
        'formulario': formulario_etiquetas_de(objeto),
        'accion': reverse('etiquetas:editar_de', args=[tipo, objeto.pk]),
        'etiquetas': objeto.etiquetas.all(),
        'csrf_token': context.get('csrf_token'),
    }
