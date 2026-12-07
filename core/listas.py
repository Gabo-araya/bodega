"""Búsqueda, filtros y paginación comunes de las listas (metodología §5.3 y §6).

Los filtros viajan en la URL (?q=…&pagina=…): una búsqueda se comparte y el botón Atrás funciona.
La entrada siempre queda acotada: un valor desconocido o inválido vale lo mismo que no darlo.
"""

from functools import reduce
from operator import or_

from django.core.paginator import Paginator
from django.db.models import Q

POR_PAGINA = 25  # Filas por página en todas las listas
LARGO_BUSQUEDA = 100  # Largo máximo del texto de búsqueda


def contiene(texto, *campos):
    """Q: `texto` aparece en alguno de los campos, sin distinguir mayúsculas ni tildes
    («rele» encuentra «Relé», D-033). Usa unaccent de PostgreSQL (migración core.0002)."""
    return reduce(or_, (Q(**{f'{campo}__unaccent__icontains': texto}) for campo in campos))


def valores_de_filtros(formulario):
    """{campo: valor limpio}, con None para lo vacío o inválido. Nunca muestra errores."""
    formulario.is_valid()
    datos = getattr(formulario, 'cleaned_data', {})
    return {nombre: datos.get(nombre) or None for nombre in formulario.fields}


def paginar(request, consulta, por_pagina=POR_PAGINA):
    """Página pedida en ?pagina=; si no es un número válido, la primera o la última.

    `pagina.rango` trae los números a mostrar, con "…" en lugar de los del medio.
    """
    pagina = Paginator(consulta, por_pagina).get_page(request.GET.get('pagina'))
    # Una lista, no el generador: el paginador va arriba y abajo y lo recorre dos veces.
    pagina.rango = list(
        pagina.paginator.get_elided_page_range(pagina.number, on_each_side=1, on_ends=1)
    )
    return pagina
