"""Filtros de plantilla para montos y estados de pedidos, y las pestañas de Inventario."""

from django import template
from django.template.defaultfilters import floatformat

from compras.costos import pesos, precio_efectivo
from compras.models import ESTADOS_POR_RECIBIR, EstadoPedido, Moneda, Pedido, PorComprar

register = template.Library()

SIMBOLOS = {Moneda.CLP: '$', Moneda.USD: 'US$'}
NOMBRES = {Moneda.CLP: 'pesos chilenos', Moneda.USD: 'dólares'}
# Monedas que se muestran siempre con centavos; las demás, solo si el monto los tiene.
CON_CENTAVOS = {Moneda.USD}

# Clases de Bootstrap con contraste suficiente en tema claro y oscuro.
CLASES_ESTADO = {
    EstadoPedido.PEDIDO: 'text-bg-secondary',
    EstadoPedido.EN_CAMINO: 'text-bg-info',
    EstadoPedido.RECIBIDO: 'text-bg-success',
    EstadoPedido.CON_PROBLEMA: 'text-bg-warning',
    EstadoPedido.CANCELADO: 'text-bg-light border',
}


@register.filter
def dinero(valor, moneda):
    """«$ 6.700» o «US$ 6,70», con separadores chilenos. Los pesos van sin decimales si el
    monto es entero; los dólares, siempre con centavos. Espacio sin corte: el símbolo y la
    cifra no se separan en dos líneas."""
    if valor is None or valor == '':
        return ''
    decimales = '2g' if moneda in CON_CENTAVOS or valor != int(valor) else '0g'
    return f'{SIMBOLOS.get(moneda, moneda)}\xa0{floatformat(valor, decimales)}'


@register.filter
def costo_efectivo(linea, subtotal_pedido=None):
    """COM-8: pesos por unidad, todo incluido (None si falta lo pagado en pesos). Sin
    `subtotal_pedido`, lo toma de la anotación de compras.costos.con_subtotal_del_pedido."""
    if subtotal_pedido is None:
        subtotal_pedido = linea.subtotal_pedido or 0
    valor = precio_efectivo(linea, subtotal_pedido)
    return None if valor is None else pesos(valor)


@register.filter
def nombre_moneda(moneda):
    return NOMBRES.get(moneda, moneda)


@register.filter
def clase_estado(estado):
    return CLASES_ESTADO.get(estado, 'text-bg-secondary')


@register.inclusion_tag('inventario/parciales/pestanas.html')
def pestanas_inventario(actual):
    """D-052: Componentes · Ubicaciones (D-063) · Por comprar · Pedidos, con lo pendiente
    contado (dos consultas)."""
    return {
        'actual': actual,
        'por_comprar': PorComprar.objects.count(),
        'por_recibir': Pedido.objects.filter(estado__in=ESTADOS_POR_RECIBIR).count(),
    }
