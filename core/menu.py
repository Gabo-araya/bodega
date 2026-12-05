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
    prefijo: str  # Comienzo de la URL: marca la sección como actual en sus subpáginas
    iteracion: int | None = None  # Si tiene, la sección es provisional
    solo_admin: bool = False

    @property
    def provisional(self):
        return self.iteracion is not None

    @property
    def url(self):
        return reverse(self.ruta)


SECCIONES = (
    Seccion('Inicio', 'inicio', 'house', '/'),
    Seccion('Inventario', 'inventario:lista', 'box-seam', '/inventario/'),
    Seccion('Por comprar', 'por_comprar:lista', 'bag', '/por-comprar/'),
    Seccion('Pedidos', 'compras:lista', 'cart', '/pedidos/'),
    Seccion('Proyectos', 'proyectos:lista', 'tools', '/proyectos/'),
    Seccion('Bitácora', 'bitacora:lista', 'journal-text', '/bitacora/'),
    Seccion('Buscar', 'buscar', 'search', '/buscar/'),  # BUS-1
    Seccion('Admin', 'admin:index', 'gear', '/admin/', solo_admin=True),
)


def es_actual(seccion, ruta_pedida):
    # Inicio solo es actual en '/': si no, todas las páginas serían "Inicio".
    if seccion.prefijo == '/':
        return ruta_pedida == '/'
    return ruta_pedida.startswith(seccion.prefijo)


def secciones_para(request):
    """Las secciones que ve este usuario, con la actual marcada."""
    return [
        {'seccion': s, 'actual': es_actual(s, request.path)}
        for s in SECCIONES
        if not s.solo_admin or request.user.is_staff
    ]
