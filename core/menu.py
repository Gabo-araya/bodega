"""Única definición del menú (metodología §5.3).

Las secciones que todavía no existen tienen una ruta provisional que anuncia en qué iteración
llegan (PRD §12). Cuando una app se crea, su sección pierde `iteracion` y apunta a la ruta real.
"""

from dataclasses import dataclass

from django.urls import reverse


@dataclass(frozen=True)
class Seccion:
    nombre: str
    ruta: str  # Nombre de la ruta en urls.py
    icono: str  # Nombre de Bootstrap Icons, sin el prefijo bi-
    prefijos: tuple  # Comienzos de URL que marcan la sección como actual en sus subpáginas
    iteracion: int | None = None  # Si tiene, la sección es provisional

    @property
    def prefijo(self):
        """El principal: el de su propia ruta."""
        return self.prefijos[0]

    @property
    def provisional(self):
        return self.iteracion is not None

    @property
    def url(self):
        return reverse(self.ruta)


# D-052: el logo lleva al inicio y la búsqueda es un cuadro en la cabecera. «Por comprar» y
# «Pedidos» son pestañas de Inventario; el admin y el tema están en Config.
SECCIONES = (
    Seccion(
        'Inventario', 'inventario:lista', 'box-seam', ('/inventario/', '/por-comprar/', '/pedidos/')
    ),
    Seccion('Proyectos', 'proyectos:lista', 'tools', ('/proyectos/',)),
    Seccion('Bitácora', 'bitacora:lista', 'journal-text', ('/bitacora/',)),
    Seccion('Config', 'config', 'gear', ('/config/',)),
)


def es_actual(seccion, ruta_pedida):
    return ruta_pedida.startswith(seccion.prefijos)


def secciones_para(request):
    """Las secciones del menú, con la actual marcada."""
    return [{'seccion': s, 'actual': es_actual(s, request.path)} for s in SECCIONES]
