"""Equivalentes de un componente (CAT-8, D-044): pares en ambos sentidos y sin cadenas
(core/pares.py)."""

from core.pares import Pares
from inventario.models import Componente, Equivalencia

pares = Pares(Equivalencia, 'componente_a', 'componente_b')
marcar, quitar, mapa = pares.marcar, pares.quitar, pares.mapa


def de(componente):
    """Sus equivalentes directos, por nombre, cada uno con lo disponible (`con_cantidades()`)."""
    return pares.de(componente, Componente.objects.con_cantidades().order_by('nombre'))
