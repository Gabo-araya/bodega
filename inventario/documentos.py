"""Un documento para varios componentes (DOC-8, D-046).

El documento sigue siendo del componente que lo subió (D-005): solo ahí se edita o se quita, y
quitarlo lo quita de todos. Los demás lo **usan** por `Componente.documentos_compartidos`, sin
copiar el archivo, y lo pueden soltar.
"""

from django.db.models import Q

from archivos.models import Adjunto
from archivos.revision import IMAGEN
from inventario.models import Componente

USOS = Componente.documentos_compartidos.through


def de(componente):
    """(propios, compartidos): sus adjuntos y los documentos de otros que usa, en una consulta.
    Cada compartido trae su `componente`, para decir de quién es."""
    usados = USOS.objects.filter(componente=componente).values('adjunto')
    adjuntos = Adjunto.objects.filter(Q(componente=componente) | Q(pk__in=usados)).select_related(
        'componente'
    )
    propios, compartidos = [], []
    for a in adjuntos:
        (propios if a.componente_id == componente.pk else compartidos).append(a)
    return propios, compartidos


def disponibles(componente):
    """Los documentos (no fotos) de otros componentes que todavía no usa."""
    return (
        Adjunto.objects.filter(componente__isnull=False)
        .exclude(componente=componente)
        .exclude(forma=IMAGEN)
        .exclude(compartido_con=componente)
        .select_related('componente')
        .order_by('componente__nombre', 'titulo')
    )
