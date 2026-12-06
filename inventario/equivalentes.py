"""Equivalentes de un componente (CAT-8, D-044): pares en ambos sentidos y sin cadenas."""

from dataclasses import dataclass

from django.db.models import Q

from inventario.models import Componente, Equivalencia


@dataclass
class Equivalente:
    """El otro componente del par (con `con_cantidades()`), la nota y la equivalencia."""

    componente: Componente
    nota: str
    pk: int


def _del_componente(pk):
    return Q(componente_a=pk) | Q(componente_b=pk)


def de(componente):
    """Sus equivalentes directos, por nombre, con lo disponible de cada uno."""
    pares = list(
        Equivalencia.objects.filter(_del_componente(componente.pk)).values_list(
            'pk', 'componente_a', 'componente_b', 'nota'
        )
    )
    if not pares:  # Lo común: sin una consulta más
        return []
    otros = {b if a == componente.pk else a: (pk, nota) for pk, a, b, nota in pares}
    componentes = Componente.objects.con_cantidades().filter(pk__in=otros).order_by('nombre')
    return [Equivalente(c, otros[c.pk][1], otros[c.pk][0]) for c in componentes]


def marcar(uno, otro, nota=''):
    """Marca el par. El que llama revisa antes que no sean el mismo ni ya estén marcados."""
    a, b = sorted((uno.pk, otro.pk))
    return Equivalencia.objects.create(componente_a_id=a, componente_b_id=b, nota=nota)


def quitar(componente, equivalencia_pk):
    """Quita el par si es de este componente; devuelve si había algo que quitar."""
    borrados, _ = Equivalencia.objects.filter(
        _del_componente(componente.pk), pk=equivalencia_pk
    ).delete()
    return bool(borrados)
