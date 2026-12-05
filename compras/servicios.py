"""Recibir un pedido (COM-4, D-021): la única forma de que quede "recibido"."""

from dataclasses import dataclass

from django.db import transaction

from compras.models import EstadoPedido, Pedido
from inventario.models import EstadoExistencia, Existencia


class NoSePuedeRecibir(Exception):
    """El mensaje está escrito para el usuario."""


@dataclass(frozen=True)
class Recepcion:
    linea: object  # LineaPedido
    cantidad: int  # Cuántas llegaron (0 si ninguna)
    ubicacion: object | None  # Dónde se guardan; obligatoria si cantidad > 0


def recibir(pedido, fecha, recepciones):
    """Suma lo recibido a las existencias (estado nuevo) y deja el pedido recibido.

    Todo en una transacción y con el pedido bloqueado: si se envía dos veces, la segunda ve
    el pedido ya recibido y no suma nada. Devuelve cuántas unidades se sumaron.
    """
    with transaction.atomic():
        bloqueado = Pedido.objects.select_for_update().get(pk=pedido.pk)
        if not bloqueado.se_puede_recibir:
            raise NoSePuedeRecibir(
                f'El pedido está «{bloqueado.get_estado_display().lower()}»: no se puede recibir.'
            )
        sumadas = 0
        for r in recepciones:
            if r.linea.pedido_id != pedido.pk:
                raise ValueError('La línea no es de este pedido.')
            if r.cantidad:
                existencia, _ = Existencia.objects.select_for_update().get_or_create(
                    componente_id=r.linea.componente_id,
                    ubicacion=r.ubicacion,
                    estado=EstadoExistencia.NUEVO,
                    defaults={'cantidad': 0},
                )
                existencia.cantidad += r.cantidad
                existencia.save()  # save() y no update(): así queda en la auditoría
                sumadas += r.cantidad
            r.linea.cantidad_recibida = r.cantidad
            r.linea.ubicacion_recibida = r.ubicacion if r.cantidad else None
            r.linea.save()
        bloqueado.estado = EstadoPedido.RECIBIDO
        bloqueado.fecha_recepcion = fecha
        bloqueado.save()
    pedido.refresh_from_db()
    return sumadas
