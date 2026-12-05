"""Formulario del proyecto (PRY-1, PRY-2, D-023, D-025)."""

import re

from django import forms
from django.db import transaction
from django.db.models import Max
from django.forms import BaseInlineFormSet

from archivos.revision import IMAGEN
from core.filas import Seccion, filas
from core.formularios import EstiloBootstrap
from core.models import Etiqueta
from proyectos.models import Objetivo, Proyecto, Tarea

MAXIMO_ETIQUETAS = 10
LARGO_ETIQUETA = Etiqueta._meta.get_field('nombre').max_length


def separar_etiquetas(texto):
    """'wifi, Bajo consumo,  WiFi' → ['wifi', 'Bajo consumo']: sin vacías ni repetidas (sin
    distinguir mayúsculas), con los espacios normalizados."""
    vistas, etiquetas = set(), []
    for parte in texto.split(','):
        nombre = re.sub(r'\s+', ' ', parte).strip()
        if nombre and nombre.lower() not in vistas:
            vistas.add(nombre.lower())
            etiquetas.append(nombre)
    return etiquetas


class FormularioProyecto(EstiloBootstrap, forms.ModelForm):
    etiquetas_texto = forms.CharField(
        label='Etiquetas',
        required=False,
        max_length=500,
        help_text='Separadas por comas, por ejemplo: riego, wifi, bajo consumo.',
    )

    class Meta:
        model = Proyecto
        fields = ['nombre', 'resumen', 'estado', 'repositorio', 'descripcion', 'portada']
        widgets = {'descripcion': forms.Textarea(attrs={'rows': 10})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['estado'].help_text = 'Sin plazos: solo se registra cuándo cambia.'
        if self.instance.pk:
            self.initial['etiquetas_texto'] = ', '.join(
                e.nombre for e in self.instance.etiquetas.all()
            )
            portada = self.fields['portada']
            portada.queryset = self.instance.adjuntos.filter(forma=IMAGEN).order_by('titulo')
            portada.empty_label = 'Sin portada'
            portada.label_from_instance = lambda a: a.titulo
            portada.help_text = 'Una de las fotos del proyecto (pestaña «Archivos»).'
            if not portada.queryset.exists():
                del self.fields['portada']
        else:
            del self.fields['portada']  # Un proyecto nuevo todavía no tiene fotos

    def clean_etiquetas_texto(self):
        etiquetas = separar_etiquetas(self.cleaned_data['etiquetas_texto'])
        if len(etiquetas) > MAXIMO_ETIQUETAS:
            raise forms.ValidationError(f'Como máximo {MAXIMO_ETIQUETAS} etiquetas.')
        if largas := [e for e in etiquetas if len(e) > LARGO_ETIQUETA]:
            raise forms.ValidationError(
                f'Cada etiqueta tiene como máximo {LARGO_ETIQUETA} caracteres: «{largas[0]}».'
            )
        return etiquetas

    @transaction.atomic
    def save(self, commit=True):
        proyecto = super().save(commit=commit)
        etiquetas = []
        for nombre in self.cleaned_data['etiquetas_texto']:
            existente = Etiqueta.objects.filter(nombre__iexact=nombre).first()
            etiquetas.append(existente or Etiqueta.objects.create(nombre=nombre))
        proyecto.etiquetas.set(etiquetas)
        return proyecto


# --- Objetivos y tareas (PRY-3, PRY-4), con core/filas.py ---


class ConOrden:
    """El orden es opcional: una fila nueva sin orden va al final de las del proyecto."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        orden = self.fields['orden']
        orden.required = False
        orden.widget.attrs['min'] = 0
        if not self.instance.pk:
            self.initial['orden'] = None  # Vacío, no el 0 del modelo: así va al final

    def save(self, commit=True):
        if self.instance.orden is None:
            hermanos = type(self.instance).objects.filter(proyecto=self.instance.proyecto)
            ultimo = hermanos.aggregate(m=Max('orden'))['m']
            self.instance.orden = 0 if ultimo is None else ultimo + 1
        return super().save(commit=commit)


class FormularioObjetivo(ConOrden, EstiloBootstrap, forms.ModelForm):
    class Meta:
        model = Objetivo
        fields = ['texto', 'estado', 'orden', 'nota_resultado']
        widgets = {'nota_resultado': forms.Textarea(attrs={'rows': 2})}


class FormularioTarea(ConOrden, EstiloBootstrap, forms.ModelForm):
    class Meta:
        model = Tarea
        fields = ['titulo', 'objetivo', 'estado', 'orden', 'detalle']
        widgets = {'detalle': forms.Textarea(attrs={'rows': 2})}


class FilasDeTareas(BaseInlineFormSet):
    """El objetivo se elige entre los del proyecto, con una sola consulta para todas las filas."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        objetivos = self.instance.objetivos.all() if self.instance.pk else Objetivo.objects.none()
        self.opciones = [('', 'Sin objetivo')] + [(o.pk, o.texto) for o in objetivos]

    def _construct_form(self, i, **kwargs):
        formulario = super()._construct_form(i, **kwargs)
        campo = formulario.fields['objetivo']
        campo.queryset = Objetivo.objects.filter(proyecto=self.instance)
        campo.choices = self.opciones
        return formulario

    @property
    def empty_form(self):
        formulario = super().empty_form
        formulario.fields['objetivo'].choices = self.opciones
        return formulario


class FormularioSoloProyecto(forms.ModelForm):
    """Sin campos: la página edita solo filas, y core.filas.guardar() necesita una ficha.
    Guardarla actualiza `modificado`, así el proyecto sube en la lista."""

    class Meta:
        model = Proyecto
        fields = []


AYUDA_ORDEN = 'El orden es opcional: las de menor número van primero; sin número, al final.'

OBJETIVOS = Seccion(
    'objetivos',
    'Objetivos',
    'Objetivo',
    'Qué tiene que lograr el proyecto. Al cumplirlo o descartarlo, anote cómo resultó. '
    f'{AYUDA_ORDEN}',
    filas(Proyecto, Objetivo, FormularioObjetivo, extra=2),
    columnas='col-12 col-md-6 col-lg-3',
)
TAREAS = Seccion(
    'tareas',
    'Tareas',
    'Tarea',
    'Lo que hay que hacer, ligado o no a un objetivo. Para ligarla a un objetivo nuevo, use '
    f'«Guardar y seguir editando» primero. {AYUDA_ORDEN}',
    filas(Proyecto, Tarea, FormularioTarea, extra=3, formset=FilasDeTareas),
    columnas='col-12 col-md-6 col-lg-3',
)
