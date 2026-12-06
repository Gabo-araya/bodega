"""Costo unitario efectivo de una línea de pedido (COM-8, D-003, D-039): el precio en pesos por
unidad, con su parte del envío y los impuestos del pedido, repartidos según el precio de cada
línea. Si se anotó lo pagado en pesos (total_clp), manda eso, y así también se convierten los
dólares. Lo usan el pedido, la ficha del componente y el costo de un proyecto (PRY-6)."""

from decimal import ROUND_HALF_UP, Decimal

from django.db.models import DecimalField, ExpressionWrapper, F, OuterRef, Subquery, Sum

from compras.models import LineaPedido, Moneda

IMPORTE = ExpressionWrapper(
    F('cantidad') * F('precio_unitario'),
    output_field=DecimalField(max_digits=14, decimal_places=2),
)


def con_subtotal_del_pedido(consulta):
    """Anota `subtotal_pedido` a cada línea: la suma de las líneas de su pedido."""
    subtotal = (
        LineaPedido.objects.filter(pedido=OuterRef('pedido'))
        .order_by()
        .values('pedido')
        .annotate(s=Sum(IMPORTE))
        .values('s')
    )
    return consulta.annotate(subtotal_pedido=Subquery(subtotal, output_field=IMPORTE.output_field))


def precio_efectivo(linea, subtotal_pedido):
    """Pesos por unidad, con su parte de envío e impuestos; None si falta el dato (un pedido en
    dólares sin lo pagado en pesos)."""
    pedido = linea.pedido
    total = subtotal_pedido + pedido.envio + pedido.impuestos
    if pedido.total_clp is not None and total > 0:
        return linea.precio_unitario * Decimal(pedido.total_clp) / total
    if pedido.moneda == Moneda.CLP and subtotal_pedido > 0:
        return linea.precio_unitario * total / subtotal_pedido
    if pedido.moneda == Moneda.CLP:
        return linea.precio_unitario
    return None


def pesos(valor):
    """Redondeado al peso."""
    return int(valor.quantize(Decimal(1), rounding=ROUND_HALF_UP))
