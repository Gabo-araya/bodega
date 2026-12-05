"""Formulario del proyecto (PRY-1, PRY-2, D-023, D-025)."""

import re

from django import forms
from django.db import transaction

from archivos.revision import IMAGEN
from core.formularios import EstiloBootstrap
from core.models import Etiqueta
from proyectos.models import Proyecto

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
