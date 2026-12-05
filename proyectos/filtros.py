"""Filtros de la lista de proyectos y de todas las bitácoras (BIT-8)."""

from django import forms

from core.formularios import EstiloBootstrap
from core.listas import LARGO_BUSQUEDA, contiene
from core.models import Etiqueta
from proyectos.models import EntradaBitacora, EstadoProyecto, Proyecto, TipoEntrada
from proyectos.servicios import FALTA_POCO, cuanto_falta

# FAC-2: cuántos componentes distintos pueden faltar en cada opción (desde, hasta).
ARMAR = {
    'ahora': (0, 0),
    'poco': (1, FALTA_POCO),
    'mucho': (FALTA_POCO + 1, None),
}


class FiltrosProyectos(EstiloBootstrap, forms.Form):
    marcar_errores = False

    q = forms.CharField(
        label='Buscar',
        required=False,
        max_length=LARGO_BUSQUEDA,
        help_text='Nombre, resumen o descripción.',
        widget=forms.TextInput(attrs={'type': 'search', 'autocomplete': 'off'}),
    )
    estado = forms.ChoiceField(label='Estado', required=False)
    etiqueta = forms.TypedChoiceField(label='Etiqueta', required=False, coerce=int)
    armar = forms.ChoiceField(
        label='Con lo disponible',
        required=False,
        help_text='Cuántos componentes distintos faltan para armarlo hoy.',
        choices=[
            ('', 'Todos'),
            ('ahora', 'Se puede armar'),
            ('poco', f'Falta poco (1 o {FALTA_POCO})'),
            ('mucho', f'Falta mucho ({FALTA_POCO + 1} o más)'),
        ],
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['estado'].choices = [('', 'Todos'), *EstadoProyecto.choices]
        self.fields['etiqueta'].choices = [('', 'Todas')] + list(
            Etiqueta.objects.filter(proyectos__isnull=False).distinct().values_list('pk', 'nombre')
        )


def filtrar_proyectos(valores):
    """Proyectos según los filtros, los modificados más recientemente primero."""
    consulta = Proyecto.objects.prefetch_related('etiquetas')
    if texto := valores['q']:
        consulta = consulta.filter(contiene(texto, 'nombre', 'resumen', 'descripcion'))
    if estado := valores['estado']:
        consulta = consulta.filter(estado=estado)
    if etiqueta := valores['etiqueta']:
        consulta = consulta.filter(etiquetas=etiqueta)
    if armar := valores['armar']:
        # Se calcula en Python (FAC-1 compara con lo disponible de cada componente), con los
        # proyectos que ya pasaron los demás filtros como subconsulta.
        desde, hasta = ARMAR[armar]
        faltan = cuanto_falta(consulta.values('pk'))
        consulta = consulta.filter(
            pk__in=[pk for pk, n in faltan.items() if n >= desde and (hasta is None or n <= hasta)]
        )
    return consulta.order_by('-modificado', '-pk')


PUBLICABLE = {'si': True, 'no': False}


class FiltrosBitacora(EstiloBootstrap, forms.Form):
    marcar_errores = False

    q = forms.CharField(
        label='Buscar',
        required=False,
        max_length=LARGO_BUSQUEDA,
        help_text='Título, texto, síntoma, causa o solución.',
        widget=forms.TextInput(attrs={'type': 'search', 'autocomplete': 'off'}),
    )
    tipo = forms.ChoiceField(
        label='Tipo', required=False, choices=[('', 'Todos'), *TipoEntrada.choices]
    )
    proyecto = forms.TypedChoiceField(label='Proyecto', required=False, coerce=int)
    publicable = forms.ChoiceField(
        label='Publicable',
        required=False,
        choices=[('', 'Todas'), ('si', 'Publicables'), ('no', 'No publicables')],
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Solo los proyectos que tienen bitácora.
        self.fields['proyecto'].choices = [('', 'Todos')] + list(
            Proyecto.objects.filter(bitacora__isnull=False)
            .distinct()
            .order_by('nombre')
            .values_list('pk', 'nombre')
        )


def filtrar_entradas(valores):
    """Entradas de todos los proyectos según los filtros, la más nueva primero."""
    consulta = EntradaBitacora.objects.select_related('proyecto')
    if texto := valores['q']:
        consulta = consulta.filter(
            contiene(texto, 'titulo', 'texto', 'sintoma', 'causa', 'solucion')
        )
    if tipo := valores['tipo']:
        consulta = consulta.filter(tipo=tipo)
    if proyecto := valores['proyecto']:
        consulta = consulta.filter(proyecto=proyecto)
    if (publicable := valores['publicable']) in PUBLICABLE:
        consulta = consulta.filter(publicable=PUBLICABLE[publicable])
    return consulta
