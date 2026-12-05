"""Crear adjuntos: el único camino para guardar un archivo subido."""

from django.conf import settings
from django.core.files.base import ContentFile

from archivos.models import Adjunto
from archivos.revision import revisar


def crear_adjunto(archivo_subido, revisado=None, **datos):
    """Revisa el archivo (archivos.revision) y lo guarda con un nombre generado.

    `revisado`: el resultado de revisar(), si el formulario ya lo hizo (así no se procesa dos
    veces). `datos`: el dueño (componente=…) y los campos del adjunto. Lanza ArchivoRechazado o
    ValidationError; en ambos casos no queda nada en el disco ni en la base.
    """
    if revisado is None:
        revisado = revisar(
            archivo_subido,
            archivo_subido.name,
            archivo_subido.size,
            settings.ADJUNTOS_TAMANO_MAXIMO,
        )
    adjunto = Adjunto(
        forma=revisado.forma,
        extension=revisado.extension,
        tipo_contenido=revisado.tipo_contenido,
        tamano=revisado.tamano,
        **datos,
    )
    # Validar antes de escribir en el disco: un dato malo no deja archivos huérfanos.
    adjunto.full_clean(exclude=['archivo', 'miniatura'])

    # El nombre que se pasa no se usa: ruta_archivo genera uno propio.
    if revisado.contenido is not None:
        adjunto.archivo.save('x', ContentFile(revisado.contenido), save=False)
    else:
        archivo_subido.seek(0)
        adjunto.archivo.save('x', archivo_subido, save=False)
    try:
        if revisado.miniatura is not None:
            adjunto.miniatura.save('x', ContentFile(revisado.miniatura), save=False)
        adjunto.save()
    except Exception:
        for campo in (adjunto.archivo, adjunto.miniatura):
            if campo:
                campo.storage.delete(campo.name)
        raise
    return adjunto
