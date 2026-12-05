"""Compras: tiendas, pedidos con sus líneas y la lista "por comprar" (PRD §5.3, D-019…D-021)."""

from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import date_format

from core.models import CampoURL, ModeloBase

CERO = Decimal('0')


class Moneda(models.TextChoices):
    """D-020. Una moneda nueva se agrega aquí."""

    CLP = 'CLP', 'Pesos chilenos (CLP)'
    USD = 'USD', 'Dólares (USD)'


class EstadoPedido(models.TextChoices):
    PEDIDO = 'pedido', 'Pedido'
    EN_CAMINO = 'en_camino', 'En camino'
    RECIBIDO = 'recibido', 'Recibido'
    CON_PROBLEMA = 'con_problema', 'Con problema'
    CANCELADO = 'cancelado', 'Cancelado'


# D-021: "recibido" no se elige a mano; se llega con la acción de recibir.
ESTADOS_ELEGIBLES = [(v, n) for v, n in EstadoPedido.choices if v != EstadoPedido.RECIBIDO]
ESTADOS_POR_RECIBIR = (EstadoPedido.PEDIDO, EstadoPedido.EN_CAMINO, EstadoPedido.CON_PROBLEMA)


def _monto(nombre, ayuda=''):
    return models.DecimalField(
        nombre,
        max_digits=12,
        decimal_places=2,
        default=CERO,
        validators=[MinValueValidator(CERO)],
        help_text=ayuda,
    )


class Tienda(ModeloBase):
    nombre = models.CharField('nombre', max_length=80, unique=True)
    sitio_web = CampoURL('sitio web', blank=True)

    class Meta:
        verbose_name = 'tienda'
        verbose_name_plural = 'tiendas'
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class Pedido(ModeloBase):
    tienda = models.ForeignKey(Tienda, on_delete=models.PROTECT, related_name='pedidos')
    vendedor = models.CharField(
        'vendedor',
        max_length=120,
        blank=True,
        help_text='En AliExpress importa más el vendedor que la tienda.',
    )
    numero_orden = models.CharField('número de orden', max_length=60, blank=True)
    fecha_compra = models.DateField('fecha de compra', default=timezone.localdate)
    fecha_recepcion = models.DateField('fecha de recepción', null=True, blank=True)
    estado = models.CharField(
        'estado', max_length=12, choices=EstadoPedido, default=EstadoPedido.PEDIDO
    )
    moneda = models.CharField('moneda', max_length=3, choices=Moneda, default=Moneda.CLP)
    envio = _monto('envío', 'En la moneda del pedido.')
    impuestos = _monto('impuestos y cargos', 'IVA, aduana u otros cargos, en la moneda del pedido.')
    total_clp = models.PositiveIntegerField(
        'total pagado en CLP',
        null=True,
        blank=True,
        help_text='Lo que realmente se cobró, con todo incluido (D-003). Sin puntos.',
    )
    nota = models.TextField('nota', blank=True)

    class Meta:
        verbose_name = 'pedido'
        verbose_name_plural = 'pedidos'
        ordering = ['-fecha_compra', '-pk']

    def __str__(self):
        return f'{self.tienda} del {date_format(self.fecha_compra)}'

    def get_absolute_url(self):
        return reverse('compras:pedido', args=[self.pk])

    def migas(self):
        """Ruta de navegación hasta este pedido: [(texto, url)]."""
        return [('Pedidos', reverse('compras:lista')), (str(self), self.get_absolute_url())]

    @property
    def recibido(self):
        return self.estado == EstadoPedido.RECIBIDO

    @property
    def se_puede_recibir(self):
        return self.estado in ESTADOS_POR_RECIBIR

    def subtotal(self):
        """Suma de las líneas, en la moneda del pedido. Usa las líneas ya traídas si las hay."""
        return sum((linea.subtotal for linea in self.lineas.all()), CERO)

    def total(self):
        return self.subtotal() + self.envio + self.impuestos


class LineaPedido(ModeloBase):
    pedido = models.ForeignKey(Pedido, on_delete=models.CASCADE, related_name='lineas')
    componente = models.ForeignKey(
        'inventario.Componente', on_delete=models.PROTECT, related_name='compras'
    )
    cantidad = models.PositiveIntegerField('cantidad', validators=[MinValueValidator(1)])
    precio_unitario = _monto('precio unitario', 'En la moneda del pedido.')
    url_producto = CampoURL('enlace del producto', blank=True, help_text='Para volver a comprarlo.')
    variante = models.CharField(
        'variante', max_length=120, blank=True, help_text='Ej.: con pines soldados, azul.'
    )
    nota = models.CharField('nota', max_length=250, blank=True)
    # D-021: los llena la recepción; vacíos mientras el pedido no se recibe.
    cantidad_recibida = models.PositiveIntegerField('cantidad recibida', null=True, editable=False)
    ubicacion_recibida = models.ForeignKey(
        'inventario.Ubicacion',
        verbose_name='guardada en',
        on_delete=models.PROTECT,
        null=True,
        editable=False,
        related_name='+',
    )

    class Meta:
        verbose_name = 'línea de pedido'
        verbose_name_plural = 'líneas de pedido'
        ordering = ['pk']

    def __str__(self):
        return f'{self.cantidad} × {self.componente}'

    @property
    def subtotal(self):
        return self.cantidad * self.precio_unitario if self.cantidad else CERO


class PorComprar(ModeloBase):
    """D-019: lo que se quiere comprar. Una fila por componente."""

    componente = models.OneToOneField(
        'inventario.Componente', on_delete=models.PROTECT, related_name='por_comprar'
    )
    cantidad = models.PositiveIntegerField('cantidad', default=1, validators=[MinValueValidator(1)])
    nota = models.CharField(
        'nota', max_length=250, blank=True, help_text='Para qué, o dónde se vio barato.'
    )

    class Meta:
        verbose_name = 'por comprar'
        verbose_name_plural = 'por comprar'
        ordering = ['creado']

    def __str__(self):
        return f'{self.cantidad} × {self.componente}'
