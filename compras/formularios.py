"""Formulario de pedidos con sus líneas (D-020), con core/filas.py."""

from django import forms
from django.core.validators import MaxValueValidator
from django.utils import timezone

from compras.models import ESTADOS_ELEGIBLES, LineaPedido, Pedido, PorComprar
from core.filas import Seccion, filas
from core.formularios import EstiloBootstrap
from inventario.models import ESTADOS_DISPONIBLES, Componente, Ubicacion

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


# --- Recibir pedido (COM-4, D-021) ---


class FormularioRecepcion(EstiloBootstrap, forms.Form):
    fecha = forms.DateField(label='Fecha de recepción', widget=FECHA, initial=timezone.localdate)


class FilaRecepcion(EstiloBootstrap, forms.Form):
    """Una línea del pedido: cuántas llegaron y dónde se guardan."""

    cantidad = forms.IntegerField(label='Llegaron', min_value=0)
    ubicacion = forms.TypedChoiceField(label='Se guardan en', coerce=int, required=False)

    def __init__(self, *args, linea, opciones, **kwargs):
        super().__init__(*args, **kwargs)
        self.linea = linea
        cantidad = self.fields['cantidad']
        # Más de lo pedido no puede llegar: si llegó de regalo, se suma en las existencias.
        cantidad.validators.append(MaxValueValidator(linea.cantidad))
        cantidad.widget.attrs.update({'min': 0, 'max': linea.cantidad})
        self.fields['ubicacion'].choices = [('', 'Elija una ubicación')] + opciones

    def clean(self):
        datos = super().clean()
        if datos.get('cantidad') and not datos.get('ubicacion'):
            self.add_error('ubicacion', 'Indique dónde se guardan.')
        return datos


def _donde_guardar(existencias, orden):
    """La ubicación que se propone: donde hay unidades disponibles (no junto a las dañadas),
    y entre esas, donde hay más; a igualdad, la primera del árbol."""
    if not existencias:
        return ''
    mejor = min(
        existencias,
        key=lambda e: (
            e.estado not in ESTADOS_DISPONIBLES,
            -e.cantidad,
            orden.get(e.ubicacion_id, 0),
        ),
    )
    return mejor.ubicacion_id


def filas_de_recepcion(pedido, datos=None):
    """Una FilaRecepcion por línea. Propone recibir todo, guardado donde ya hay de ese
    componente (_donde_guardar)."""
    opciones = Ubicacion.en_orden_de_arbol()
    orden = {pk: i for i, (pk, _) in enumerate(opciones)}
    lineas = list(
        pedido.lineas.select_related('componente').prefetch_related('componente__existencias')
    )
    filas = []
    for linea in lineas:
        donde = _donde_guardar(list(linea.componente.existencias.all()), orden)
        inicial = {'cantidad': linea.cantidad, 'ubicacion': donde}
        filas.append(
            FilaRecepcion(
                datos, prefix=f'linea-{linea.pk}', initial=inicial, linea=linea, opciones=opciones
            )
        )
    return filas


# --- Por comprar (D-019) ---


class FormularioPorComprar(EstiloBootstrap, forms.ModelForm):
    class Meta:
        model = PorComprar
        fields = ['cantidad', 'nota']
        widgets = {'cantidad': forms.NumberInput(attrs={'min': '1'})}
