"""Formulario de pedidos con sus líneas (D-020), con core/filas.py."""

from django import forms

from compras.models import ESTADOS_ELEGIBLES, LineaPedido, Pedido
from core.filas import Seccion, filas
from core.formularios import EstiloBootstrap
from inventario.models import Componente

FECHA = forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d')


class FormularioPedido(EstiloBootstrap, forms.ModelForm):
    class Meta:
        model = Pedido
        fields = [
            'tienda',
            'vendedor',
            'numero_orden',
            'fecha_compra',
            'estado',
            'fecha_recepcion',
            'moneda',
            'envio',
            'impuestos',
            'total_clp',
            'nota',
        ]
        widgets = {
            'fecha_compra': FECHA,
            'fecha_recepcion': FECHA,
            'envio': forms.NumberInput(attrs={'step': '0.01', 'min': '0'}),
            'impuestos': forms.NumberInput(attrs={'step': '0.01', 'min': '0'}),
            'total_clp': forms.NumberInput(attrs={'step': '1', 'min': '0'}),
            'nota': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['tienda'].empty_label = 'Elija una tienda'
        estado = self.fields['estado']
        if self.instance.recibido:
            # D-021: un pedido recibido sigue recibido; su estado ya no se cambia aquí.
            estado.disabled = True
            estado.help_text = 'Recibido con «Recibir pedido».'
        else:
            estado.choices = ESTADOS_ELEGIBLES
            estado.help_text = '«Recibido» se marca con «Recibir pedido», que suma al inventario.'


class FormularioLinea(EstiloBootstrap, forms.ModelForm):
    class Meta:
        model = LineaPedido
        fields = ['componente', 'cantidad', 'precio_unitario', 'variante', 'url_producto', 'nota']
        widgets = {
            'cantidad': forms.NumberInput(attrs={'min': '1'}),
            'precio_unitario': forms.NumberInput(attrs={'step': '0.01', 'min': '0'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        campo = self.fields['componente']
        # Activos y, si la línea ya existe, también su componente aunque esté desactivado.
        activos = Componente.objects.filter(activo=True)
        if self.instance.componente_id:
            activos = activos | Componente.objects.filter(pk=self.instance.componente_id)
        campo.queryset = activos.order_by('nombre')
        campo.empty_label = 'Elija un componente'
        campo.label_from_instance = lambda c: f'{c.nombre} ({c.modelo})' if c.modelo else c.nombre


LINEAS = Seccion(
    'lineas',
    'Qué se compró',
    'Línea',
    'Un componente por línea, con el precio unitario en la moneda del pedido. Si el componente '
    'no está en el inventario, créelo primero.',
    filas(Pedido, LineaPedido, FormularioLinea, extra=3),
    columnas='col-12 col-md-6 col-lg-4',
)
