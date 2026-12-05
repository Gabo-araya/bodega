"""Ajustes a mano del inventario (INV-5, D-037): lo que se perdió, se rompió o se contó mal."""

from django.db import transaction

from inventario.models import MOTIVOS_QUE_SACAN, AjusteInventario, Existencia, MotivoAjuste


class NoSePuedeAjustar(Exception):
    """El mensaje está escrito para el usuario."""


def ajustar(existencia_pk, diferencia, motivo, nota=''):
    """Suma o resta `diferencia` a una existencia y deja el ajuste con su motivo.

    En una transacción, con la existencia bloqueada: dos envíos seguidos no restan dos veces
    lo que solo alcanza para una. La existencia que queda en 0 se conserva (dice dónde iba).
    Puede dejar el disponible bajo lo reservado en proyectos: la ficha lo muestra (D-022).
    """
    if diferencia == 0:
        raise NoSePuedeAjustar('La cantidad debe ser mayor que 0.')
    if motivo == MotivoAjuste.INSTALADO:
        raise NoSePuedeAjustar('Para instalar, use la pestaña Materiales del proyecto.')
    if diferencia > 0 and motivo in MOTIVOS_QUE_SACAN:
        raise NoSePuedeAjustar(
            f'«{MotivoAjuste(motivo).label}» saca unidades: elija «Salen», o el motivo '
            '«Conteo corregido» u «Otro».'
        )
    with transaction.atomic():
        existencia = Existencia.objects.select_for_update().get(pk=existencia_pk)
        if existencia.cantidad + diferencia < 0:
            raise NoSePuedeAjustar(
                f'En esa ubicación hay {existencia.cantidad}: no pueden salir {-diferencia}.'
            )
        existencia.cantidad += diferencia
        existencia.save(update_fields=['cantidad', 'modificado'])
        return AjusteInventario.objects.create(
            componente_id=existencia.componente_id,
            ubicacion_id=existencia.ubicacion_id,
            estado=existencia.estado,
            diferencia=diferencia,
            motivo=motivo,
            nota=nota,
        )
