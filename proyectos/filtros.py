"""Filtros de la lista de proyectos y de todas las bitácoras (BIT-8)."""

from django import forms
from django.db.models import Q

from core.formularios import EstiloBootstrap
from core.listas import LARGO_BUSQUEDA
from core.models import Etiqueta
from proyectos.models import EntradaBitacora, EstadoProyecto, Proyecto, TipoEntrada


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
        consulta = consulta.filter(
            Q(nombre__icontains=texto)
            | Q(resumen__icontains=texto)
            | Q(descripcion__icontains=texto)
        )
    if estado := valores['estado']:
        consulta = consulta.filter(estado=estado)
    if etiqueta := valores['etiqueta']:
        consulta = consulta.filter(etiquetas=etiqueta)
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
            Q(titulo__icontains=texto)
            | Q(texto__icontains=texto)
            | Q(sintoma__icontains=texto)
            | Q(causa__icontains=texto)
            | Q(solucion__icontains=texto)
        )
    if tipo := valores['tipo']:
        consulta = consulta.filter(tipo=tipo)
    if proyecto := valores['proyecto']:
        consulta = consulta.filter(proyecto=proyecto)
    if (publicable := valores['publicable']) in PUBLICABLE:
        consulta = consulta.filter(publicable=PUBLICABLE[publicable])
    return consulta
