"""Un documento para varios componentes (DOC-8, D-046).

El documento sigue siendo del componente que lo subió (D-005): solo ahí se edita o se quita, y
quitarlo lo quita de todos. Los demás lo **usan** por `Componente.documentos_compartidos`, sin
copiar el archivo, y lo pueden soltar. Desde la iteración 12 (D-065), también las fotos.
"""

from django.db.models import Q

from archivos.models import Adjunto
from archivos.revision import IMAGEN
from inventario.models import Componente, Ubicacion

USOS = Componente.documentos_compartidos.through


def de(componente):
    """(propios, compartidos, de_ubicaciones), en una consulta: sus adjuntos, los de otros que
    usa (cada uno trae su `componente`, para decir de quién es) y las fotos de las ubicaciones
    donde está (D-065; con su `ubicacion` y `fecha_foto`, para archivos/parciales/galeria.html)."""
    usados = USOS.objects.filter(componente=componente).values('adjunto')
    donde = Ubicacion.objects.filter(existencias__componente=componente)
    de_ubicacion = Q(ubicacion__in=donde, forma=IMAGEN)
    adjuntos = Adjunto.objects.filter(
        Q(componente=componente) | Q(pk__in=usados) | de_ubicacion
    ).select_related('componente', 'ubicacion')
    propios, compartidos, de_ubicaciones = [], [], []
    for a in adjuntos:
        if a.ubicacion_id:
            a.fecha_foto = a.creado
            de_ubicaciones.append(a)
        elif a.componente_id == componente.pk:
            propios.append(a)
        else:
            compartidos.append(a)
    return propios, compartidos, de_ubicaciones


def disponibles(componente):
    """Los documentos y fotos (D-065) de otros componentes que todavía no usa."""
    return (
        Adjunto.objects.filter(componente__isnull=False)
        .exclude(componente=componente)
        .exclude(compartido_con=componente)
        .select_related('componente')
        .order_by('componente__nombre', 'titulo')
    )
