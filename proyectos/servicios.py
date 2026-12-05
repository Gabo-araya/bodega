"""Materiales y el inventario (D-022): instalar descuenta con un ajuste; factibilidad (FAC-1)."""

from dataclasses import dataclass

from django.db import transaction

from compras.models import LineaPedido
from inventario.models import ESTADOS_DISPONIBLES, AjusteInventario, Componente, Existencia
from proyectos.models import Material, Situacion


class NoSePuedeInstalar(Exception):
    """El mensaje está escrito para el usuario."""


def instalar(material_pk, existencia_pk):
    """Descuenta el material de una existencia en buen estado y lo deja instalado.

    En una transacción, con el material y la existencia bloqueados: dos envíos seguidos no
    descuentan dos veces. Un material asignado ya tenía su reserva; uno considerado necesita
    que haya disponible, para no dejar sin piezas a lo que otros proyectos tienen asignado.
    """
    with transaction.atomic():
        material = (
            Material.objects.select_for_update(of=('self',))
            .select_related('proyecto', 'componente')
            .get(pk=material_pk)
        )
        if material.situacion == Situacion.INSTALADO:
            raise NoSePuedeInstalar('Ese material ya estaba instalado.')
        existencia = (
            Existencia.objects.select_for_update()
            .filter(componente=material.componente_id, estado__in=ESTADOS_DISPONIBLES)
            .filter(pk=existencia_pk)
            .first()
        )
        if existencia is None:
            raise NoSePuedeInstalar('Elija una ubicación con unidades nuevas o usadas.')
        if existencia.cantidad < material.cantidad:
            raise NoSePuedeInstalar(
                f'En esa ubicación hay {existencia.cantidad} y el material pide '
                f'{material.cantidad}.'
            )
        if material.situacion == Situacion.CONSIDERADO:
            disponible = Componente.objects.con_cantidades().get(pk=material.componente_id)
            if disponible.disponible < material.cantidad:
                raise NoSePuedeInstalar(
                    f'Solo hay {max(disponible.disponible, 0)} disponibles: el resto está '
                    'reservado en otros proyectos.'
                )
        existencia.cantidad -= material.cantidad
        existencia.save(update_fields=['cantidad', 'modificado'])
        AjusteInventario.objects.create(
            componente=material.componente,
            ubicacion_id=existencia.ubicacion_id,
            estado=existencia.estado,
            diferencia=-material.cantidad,
            motivo=f'Instalado en «{material.proyecto}»'[:200],
            material=material,
        )
        material.situacion = Situacion.INSTALADO
        material.save(update_fields=['situacion', 'modificado'])
        return material


@dataclass
class Faltante:
    componente: Componente
    necesita: int  # Lo considerado, sin reservar
    disponible: int
    ultima_compra: LineaPedido | None = None

    @property
    def falta(self):
        return max(self.necesita - self.disponible, 0)


def factibilidad(materiales):
    """FAC-1: lo que falta para armar el proyecto con lo disponible, por componente.

    Lo asignado ya está reservado; lo instalado ya está en el proyecto. Lo considerado se
    compara con el disponible de hoy, que puede estar bajo 0 si se dañó algo reservado.
    """
    necesita = {}
    for m in materiales:
        if m.situacion == Situacion.CONSIDERADO:
            necesita[m.componente_id] = necesita.get(m.componente_id, 0) + m.cantidad
        elif m.situacion == Situacion.ASIGNADO:
            necesita.setdefault(m.componente_id, 0)
    if not necesita:
        return []
    cantidades = Componente.objects.con_cantidades().in_bulk(list(necesita))
    faltantes = [
        Faltante(cantidades[pk], n, cantidades[pk].disponible)
        for pk, n in necesita.items()
        if n > cantidades[pk].disponible
    ]
    # FAC-3: la última compra con enlace, para volver a pedirlo (una consulta para todos).
    ultimas = (
        LineaPedido.objects.filter(componente__in=[f.componente.pk for f in faltantes])
        .exclude(url_producto='')
        .select_related('pedido__tienda')
        # componente_id, no componente: este ordenaría por el nombre (Meta.ordering) y
        # DISTINCT ON exige el mismo orden.
        .order_by('componente_id', '-pedido__fecha_compra', '-pk')
        .distinct('componente_id')
    )
    por_componente = {linea.componente_id: linea for linea in ultimas}
    for f in faltantes:
        f.ultima_compra = por_componente.get(f.componente.pk)
    return sorted(faltantes, key=lambda f: f.componente.nombre)
