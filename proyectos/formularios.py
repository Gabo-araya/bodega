"""Formulario del proyecto (PRY-1, PRY-2, D-023, D-025)."""

import re

from django import forms
from django.db import transaction
from django.db.models import Max, Sum
from django.forms import BaseInlineFormSet

from archivos.revision import IMAGEN
from core.filas import Seccion, filas
from core.formularios import EstiloBootstrap
from core.models import Etiqueta
from inventario.formularios import elegir_componente
from inventario.models import Componente
from proyectos.models import (
    ESTADOS_QUE_NO_RESERVAN,
    Material,
    Objetivo,
    Proyecto,
    Situacion,
    Tarea,
)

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


# --- Materiales (PRY-5, D-022) ---

SITUACIONES_EDITABLES = [
    (v, n) for v, n in Situacion.choices if v != Situacion.INSTALADO
]  # Instalar descuenta del inventario: tiene su propia pantalla


class FormularioMaterial(EstiloBootstrap, forms.ModelForm):
    class Meta:
        model = Material
        fields = ['componente', 'cantidad', 'situacion', 'rol', 'nota']
        widgets = {'cantidad': forms.NumberInput(attrs={'min': '1'})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['situacion'].choices = SITUACIONES_EDITABLES


class FilasDeMateriales(BaseInlineFormSet):
    """Materiales no instalados. Los componentes se consultan una vez para todas las filas, y
    asignar se limita a lo que hay para este proyecto (D-022)."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault('queryset', Material.objects.exclude(situacion=Situacion.INSTALADO))
        super().__init__(*args, **kwargs)
        campo = forms.ModelChoiceField(queryset=Componente.objects.none())
        ya_usados = (
            list(self.instance.materiales.values_list('componente', flat=True))
            if self.instance.pk
            else []
        )
        elegir_componente(campo, incluir=ya_usados)
        self.componentes = campo.queryset
        self.opciones = list(campo.choices)

    def _construct_form(self, i, **kwargs):
        formulario = super()._construct_form(i, **kwargs)
        self._preparar(formulario)
        return formulario

    @property
    def empty_form(self):
        formulario = super().empty_form
        self._preparar(formulario)
        return formulario

    def _preparar(self, formulario):
        campo = formulario.fields['componente']
        campo.queryset = self.componentes
        campo.choices = self.opciones

    def clean(self):
        super().clean()
        pedidas = {}  # componente: [(formulario, cantidad)] de las filas asignadas
        for f in self.forms:
            datos = getattr(f, 'cleaned_data', None)
            if not datos or datos.get('DELETE') or datos.get('situacion') != Situacion.ASIGNADO:
                continue
            if datos.get('componente') and datos.get('cantidad'):
                pedidas.setdefault(datos['componente'], []).append((f, datos['cantidad']))
        if not pedidas:
            return
        cantidades = Componente.objects.con_cantidades().in_bulk([c.pk for c in pedidas])
        propias = {}
        if self.instance.pk and self.instance.estado not in ESTADOS_QUE_NO_RESERVAN:
            # Lo que este proyecto ya tenía reservado vuelve a contar para él.
            propias = dict(
                self.instance.materiales.filter(situacion=Situacion.ASIGNADO)
                .values('componente')
                .annotate(s=Sum('cantidad'))
                .values_list('componente', 's')
            )
        for componente, filas_asignadas in pedidas.items():
            alcanza = cantidades[componente.pk].disponible + propias.get(componente.pk, 0)
            total = sum(n for _, n in filas_asignadas)
            if total > alcanza:
                mensaje = (
                    f'No alcanza para asignar {total}: hay {max(alcanza, 0)} disponibles para '
                    'este proyecto. Déjelo como «considerado» y aparecerá en lo que falta.'
                )
                for f, _ in filas_asignadas:
                    f.add_error('situacion', mensaje)


MATERIALES = Seccion(
    'materiales',
    'Materiales',
    'Material',
    'Qué componentes usa el proyecto. «Considerado»: se piensa usar, no toca el inventario. '
    '«Asignado»: se reserva y deja de estar disponible para otros proyectos. Para instalarlo '
    '(se descuenta del inventario) use «Instalar» en la pestaña Materiales.',
    filas(Proyecto, Material, FormularioMaterial, extra=3, formset=FilasDeMateriales),
    columnas='col-12 col-md-6 col-lg-4',
)


class FormularioInstalar(forms.Form):
    """De dónde salen las piezas: una existencia en buen estado con suficientes unidades."""

    existencia = forms.TypedChoiceField(
        label='Se sacan de',
        coerce=int,
        widget=forms.RadioSelect,
        error_messages={
            'required': 'Elija de dónde se sacan.',
            'invalid_choice': 'Elija una de las ubicaciones de la lista.',
        },
    )

    def __init__(self, *args, material, existencias, **kwargs):
        super().__init__(*args, **kwargs)
        alcanzan = sorted(
            (e for e in existencias if e.cantidad >= material.cantidad), key=lambda e: -e.cantidad
        )
        campo = self.fields['existencia']
        campo.choices = [
            (e.pk, f'{e.ubicacion.ruta} · {e.get_estado_display().lower()} · hay {e.cantidad}')
            for e in alcanzan
        ]
        if alcanzan:
            campo.initial = alcanzan[0].pk  # Se propone donde hay más
