"""Página completa o fragmento HTMX (metodología §5.3)."""

from django.shortcuts import render
from django.utils.cache import patch_vary_headers


def es_parcial(request):
    """HTMX pide un fragmento, salvo al restaurar el historial (botón Atrás)."""
    return bool(request.htmx) and not request.htmx.history_restore_request


def render_htmx(request, plantilla, plantilla_parcial, contexto):
    parcial = es_parcial(request)
    respuesta = render(
        request, plantilla_parcial if parcial else plantilla, {**contexto, 'es_parcial': parcial}
    )
    # La misma URL entrega HTML distinto según HX-Request: que el caché no los mezcle.
    patch_vary_headers(respuesta, ['HX-Request'])
    return respuesta
