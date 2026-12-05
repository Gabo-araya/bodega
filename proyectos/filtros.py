"""Filtros de la lista de proyectos."""

from django import forms
from django.db.models import Q

from core.formularios import EstiloBootstrap
from core.listas import LARGO_BUSQUEDA
from core.models import Etiqueta
from proyectos.models import EstadoProyecto, Proyecto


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
