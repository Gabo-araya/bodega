"""Entrega de adjuntos, siempre con sesión (DOC-5): los archivos no tienen una URL pública."""

from csp.decorators import csp_update
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_GET

from archivos.models import Adjunto


def _entregar(archivo, tipo_contenido, nombre, adjunto_forzado):
    respuesta = FileResponse(
        archivo.open('rb'),
        content_type=tipo_contenido,
        as_attachment=adjunto_forzado,
        filename=nombre,
    )
    # Metodología §8.2: las descargas no quedan en el caché del navegador ni de un proxy.
    respuesta['Cache-Control'] = 'no-store'
    return respuesta


@require_GET
@csp_update({'object-src': ["'self'"]})  # El visor de PDF del navegador
def ver(request, pk):
    """Imágenes y PDF se muestran en el navegador; lo demás siempre se descarga (D-017)."""
    adjunto = get_object_or_404(Adjunto, pk=pk)
    return _entregar(
        adjunto.archivo,
        adjunto.tipo_contenido,
        adjunto.nombre_descarga,
        adjunto_forzado=adjunto.forma not in ('imagen', 'pdf'),
    )


@require_GET
def descargar(request, pk):
    adjunto = get_object_or_404(Adjunto, pk=pk)
    return _entregar(
        adjunto.archivo, adjunto.tipo_contenido, adjunto.nombre_descarga, adjunto_forzado=True
    )


@require_GET
def miniatura(request, pk):
    adjunto = get_object_or_404(Adjunto.objects.exclude(miniatura=''), pk=pk)
    return _entregar(adjunto.miniatura, 'image/webp', 'miniatura.webp', adjunto_forzado=False)
