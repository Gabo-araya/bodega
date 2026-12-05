"""Costo estimado de un proyecto (PRY-6, D-039).

Cada material vale lo que costó **la última compra** de su componente, **todo incluido**: el
envío y los impuestos del pedido se reparten en proporción al precio de cada línea, y si se
anotó lo pagado en pesos (total_clp), manda eso (también convierte los dólares). Sin ajustar
por inflación: cada precio dice de qué **semestre** es, y el total, de qué semestres son sus
precios.
"""

from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal

from django.db.models import DecimalField, ExpressionWrapper, F, OuterRef, Subquery, Sum

from compras.models import EstadoPedido, LineaPedido, Moneda
from proyectos.models import Situacion

# El desglose del total, en este orden: lo que ya está puesto, lo apartado y lo que falta decidir.
NOMBRES_SITUACION = {
    Situacion.INSTALADO: 'Instalado',
    Situacion.ASIGNADO: 'Reservado',
    Situacion.CONSIDERADO: 'Considerado',
}
SIN_TOTAL_EN_PESOS = 'Comprado en dólares, sin lo pagado en pesos'
NUNCA_COMPRADO = 'Sin compras registradas'


def semestre(fecha):
    """«1.er semestre 2026» o «2.º semestre 2026»."""
    return f'1.er semestre {fecha.year}' if fecha.month <= 6 else f'2.º semestre {fecha.year}'


def _clave_semestre(fecha):
    return (fecha.year, 1 if fecha.month <= 6 else 2)


@dataclass
class Precio:
    """Precio unitario en pesos de la última compra, o por qué no lo hay."""

    linea: LineaPedido | None
    unitario: Decimal | None = None
    falta: str = ''

    @property
    def semestre(self):
        return semestre(self.linea.pedido.fecha_compra) if self.linea else ''


def precio_efectivo(linea, subtotal_pedido):
    """Pesos por unidad, con su parte de envío e impuestos; None si falta el dato."""
    pedido = linea.pedido
    total = subtotal_pedido + pedido.envio + pedido.impuestos
    if pedido.total_clp is not None and total > 0:
        return linea.precio_unitario * Decimal(pedido.total_clp) / total
    if pedido.moneda == Moneda.CLP and subtotal_pedido > 0:
        return linea.precio_unitario * total / subtotal_pedido
    if pedido.moneda == Moneda.CLP:
        return linea.precio_unitario
    return None


def precios(componentes):
    """{componente_id: Precio} de la última compra no cancelada; una consulta."""
    if not componentes:
        return {}
    importe = ExpressionWrapper(
        F('cantidad') * F('precio_unitario'),
        output_field=DecimalField(max_digits=14, decimal_places=2),
    )
    subtotal = (
        LineaPedido.objects.filter(pedido=OuterRef('pedido'))
        .order_by()
        .values('pedido')
        .annotate(s=Sum(importe))
        .values('s')
    )
    lineas = (
        LineaPedido.objects.filter(componente__in=componentes)
        .exclude(pedido__estado=EstadoPedido.CANCELADO)
        .select_related('pedido__tienda')
        .annotate(subtotal_pedido=Subquery(subtotal, output_field=importe.output_field))
        # componente_id: DISTINCT ON exige el mismo orden (ver ultimas_compras).
        .order_by('componente_id', '-pedido__fecha_compra', '-pk')
        .distinct('componente_id')
    )
    resultado = {}
    for linea in lineas:
        unitario = precio_efectivo(linea, linea.subtotal_pedido or Decimal(0))
        resultado[linea.componente_id] = Precio(
            linea, unitario, '' if unitario is not None else SIN_TOTAL_EN_PESOS
        )
    return resultado


@dataclass
class CostoMaterial:
    material: object
    precio: Precio

    @property
    def unitario(self):
        return None if self.precio.unitario is None else pesos(self.precio.unitario)

    @property
    def subtotal(self):
        """Con el precio por unidad ya redondeado: «$ 9 c/u» por 4 da «$ 36», como se lee."""
        if self.unitario is None:
            return None
        return self.unitario * self.material.cantidad


@dataclass
class Costo:
    materiales: list
    por_situacion: dict = field(default_factory=dict)  # {etiqueta de la situación: pesos}
    total: int = 0
    sin_precio: list = field(default_factory=list)
    desde: str = ''
    hasta: str = ''

    @property
    def semestres(self):
        """«precios del 2.º semestre 2025» o «… del 1.er semestre 2024 al 2.º semestre 2026»."""
        if not self.desde:
            return ''
        if self.desde == self.hasta:
            return f'precios del {self.desde}'
        return f'precios del {self.desde} al {self.hasta}'


def pesos(valor):
    """Redondeado al peso."""
    return int(valor.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def costo(materiales):
    """PRY-6: el costo de los materiales (con `componente`), por situación, en dos consultas
    como máximo (una si ya vienen los materiales)."""
    materiales = list(materiales)
    lista = precios({m.componente_id for m in materiales})
    resultado = Costo([])
    totales = dict.fromkeys(NOMBRES_SITUACION, 0)
    fechas = []
    for m in materiales:
        precio = lista.get(m.componente_id) or Precio(None, falta=NUNCA_COMPRADO)
        cm = CostoMaterial(m, precio)
        resultado.materiales.append(cm)
        if cm.subtotal is None:
            resultado.sin_precio.append(cm)
            continue
        totales[m.situacion] += cm.subtotal
        fechas.append(precio.linea.pedido.fecha_compra)
    resultado.por_situacion = {NOMBRES_SITUACION[s]: v for s, v in totales.items() if v}
    resultado.total = sum(totales.values())
    if fechas:
        resultado.desde = semestre(min(fechas, key=_clave_semestre))
        resultado.hasta = semestre(max(fechas, key=_clave_semestre))
    return resultado
