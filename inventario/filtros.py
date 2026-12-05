"""Filtros del inventario: la lista y, más adelante, su exportación (INV-8) usan los mismos."""

from django import forms
from django.db.models import F, Prefetch

from core.formularios import EstiloBootstrap
from core.listas import LARGO_BUSQUEDA, contiene
from core.models import Etiqueta
from inventario.models import Categoria, Componente, Existencia, Ubicacion

STOCK_CON = 'con'
STOCK_SIN = 'sin'
STOCK_POCOS = 'pocos'
OPCIONES_STOCK = [
    ('', 'Todos'),
    (STOCK_CON, 'Con disponible'),
    (STOCK_SIN, 'Sin disponible'),
    (STOCK_POCOS, 'Bajo su mínimo'),
]


class FiltrosInventario(EstiloBootstrap, forms.Form):
    marcar_errores = False

    q = forms.CharField(
        label='Buscar',
        required=False,
        max_length=LARGO_BUSQUEDA,
        help_text='Nombre, modelo, fabricante o resumen.',
        widget=forms.TextInput(attrs={'type': 'search', 'autocomplete': 'off'}),
    )
    categoria = forms.TypedChoiceField(label='Categoría', required=False, coerce=int)
    ubicacion = forms.TypedChoiceField(label='Ubicación', required=False, coerce=int)
    stock = forms.ChoiceField(label='Disponible', required=False, choices=OPCIONES_STOCK)
    etiqueta = forms.TypedChoiceField(label='Etiqueta', required=False, coerce=int)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['etiqueta'].choices = [('', 'Todas')] + list(
            Etiqueta.objects.filter(componentes__isnull=False)
            .distinct()
            .values_list('pk', 'nombre')
        )
        self.fields['categoria'].choices = [('', 'Todas')] + Categoria.en_orden_de_arbol()
        self.fields['ubicacion'].choices = [('', 'Todas')] + Ubicacion.en_orden_de_arbol()


def filtrar_componentes(valores):
    """Componentes activos según los filtros, con sus cantidades y existencias precargadas."""
    consulta = Componente.objects.activos()

    if texto := valores['q']:
        consulta = consulta.filter(contiene(texto, 'nombre', 'modelo', 'fabricante', 'resumen'))
    if categoria := valores['categoria']:
        consulta = consulta.filter(categoria__in=Categoria.con_descendientes(categoria))
    if etiqueta := valores['etiqueta']:
        consulta = consulta.filter(etiquetas=etiqueta)
    if ubicacion := valores['ubicacion']:
        # Subconsulta: un join directo duplicaría filas y alteraría las sumas de cantidades.
        en_ubicacion = Existencia.objects.filter(
            ubicacion__in=Ubicacion.con_descendientes(ubicacion)
        ).values('componente')
        consulta = consulta.filter(pk__in=en_ubicacion)

    consulta = consulta.con_cantidades()
    if valores['stock'] == STOCK_CON:
        consulta = consulta.filter(disponible__gt=0)
    elif valores['stock'] == STOCK_SIN:
        # Puede quedar bajo 0 si se dañó una pieza ya asignada a un proyecto (D-022).
        consulta = consulta.filter(disponible__lte=0)
    elif valores['stock'] == STOCK_POCOS:
        consulta = consulta.filter(disponible__lt=F('cantidad_minima'))  # NULL: sin mínimo

    existencias = Existencia.objects.select_related('ubicacion__padre__padre')
    return (
        consulta.select_related('categoria__padre__padre')
        .prefetch_related(Prefetch('existencias', queryset=existencias), 'etiquetas')
        .order_by('nombre', 'pk')
    )
