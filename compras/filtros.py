"""Filtros de la lista de pedidos."""

from django import forms
from django.db.models import Count, DecimalField, ExpressionWrapper, F, Q, Sum, Value
from django.db.models.functions import Coalesce

from compras.models import ESTADOS_POR_RECIBIR, EstadoPedido, LineaPedido, Pedido, Tienda
from core.formularios import EstiloBootstrap
from core.listas import LARGO_BUSQUEDA

PENDIENTES = 'pendientes'


class FiltrosPedidos(EstiloBootstrap, forms.Form):
    marcar_errores = False

    q = forms.CharField(
        label='Buscar',
        required=False,
        max_length=LARGO_BUSQUEDA,
        help_text='Número de orden, vendedor, nota o componente.',
        widget=forms.TextInput(attrs={'type': 'search', 'autocomplete': 'off'}),
    )
    estado = forms.ChoiceField(label='Estado', required=False)
    tienda = forms.TypedChoiceField(label='Tienda', required=False, coerce=int)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['estado'].choices = [
            ('', 'Todos'),
            (PENDIENTES, 'Por recibir'),
            *EstadoPedido.choices,
        ]
        self.fields['tienda'].choices = [('', 'Todas')] + list(
            Tienda.objects.values_list('pk', 'nombre')
        )


def filtrar_pedidos(valores):
    """Pedidos según los filtros, con su tienda, número de líneas y subtotal."""
    consulta = Pedido.objects.select_related('tienda')
    if texto := valores['q']:
        # Subconsulta: un join con las líneas duplicaría pedidos y alteraría las sumas.
        con_componente = LineaPedido.objects.filter(componente__nombre__icontains=texto).values(
            'pedido'
        )
        consulta = consulta.filter(
            Q(numero_orden__icontains=texto)
            | Q(vendedor__icontains=texto)
            | Q(nota__icontains=texto)
            | Q(pk__in=con_componente)
        )
    if estado := valores['estado']:
        if estado == PENDIENTES:
            consulta = consulta.filter(estado__in=ESTADOS_POR_RECIBIR)
        else:
            consulta = consulta.filter(estado=estado)
    if tienda := valores['tienda']:
        consulta = consulta.filter(tienda=tienda)
    monto = DecimalField(max_digits=14, decimal_places=2)
    subtotal = Coalesce(
        Sum(F('lineas__cantidad') * F('lineas__precio_unitario'), output_field=monto),
        Value(0, output_field=monto),
    )
    # monto_total, no total: el modelo ya tiene un método total().
    return consulta.annotate(
        n_lineas=Count('lineas'),
        monto_total=ExpressionWrapper(subtotal + F('envio') + F('impuestos'), output_field=monto),
    ).order_by('-fecha_compra', '-pk')
