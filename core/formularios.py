"""Piezas comunes de los formularios."""

import re

from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.db import transaction
from django.urls import reverse_lazy

from core.models import Etiqueta

# Clase de Bootstrap según el tipo de control.
CLASES_WIDGET = {
    forms.CheckboxInput: 'form-check-input',
    forms.Select: 'form-select',
    forms.SelectMultiple: 'form-select',
    forms.CheckboxSelectMultiple: 'form-check-input',
    forms.RadioSelect: 'form-check-input',  # D-069: el primero (permiso de un token)
}
CLASE_POR_DEFECTO = 'form-control'


def buscable(campo):
    """D-050: la lista del campo se busca al escribir (static/js/buscador.js)."""
    campo.widget.attrs['data-buscable'] = ''


class EstiloBootstrap:
    """Da a cada campo su clase de Bootstrap y, si tiene errores, los liga al campo.

    Con errores, el campo queda con `is-invalid` y `aria-describedby` apunta al texto del
    error (y a la ayuda, si tiene), para que un lector de pantalla lo lea al llegar al campo.
    Django ya agrega `aria-invalid`. Los ids coinciden con templates/parciales/campo.html.
    Los formularios de filtros ponen `marcar_errores = False`: ahí un valor inválido se ignora.
    """

    marcar_errores = True

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            clase = CLASES_WIDGET.get(type(campo.widget), CLASE_POR_DEFECTO)
            campo.widget.attrs['class'] = f'{campo.widget.attrs.get("class", "")} {clase}'.strip()

    def full_clean(self):
        super().full_clean()
        if not self.marcar_errores:
            return
        for nombre in self.errors:
            if nombre not in self.fields:
                continue  # Errores generales del formulario, sin campo
            campo = self[nombre]
            widget = self.fields[nombre].widget
            widget.attrs['class'] += ' is-invalid'
            descripciones = [f'{campo.auto_id}_errores']
            if campo.help_text:
                descripciones.append(f'{campo.auto_id}_helptext')
            widget.attrs['aria-describedby'] = ' '.join(descripciones)


class FormularioEntrar(EstiloBootstrap, AuthenticationForm):
    pass


# --- Etiquetas libres (D-006, D-025), de proyectos y componentes ---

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


class ConEtiquetas:
    """Para un ModelForm cuyo modelo tiene `etiquetas` (ManyToMany a core.Etiqueta): un campo
    de texto separado por comas que crea las etiquetas nuevas y reusa las que ya existen, sin
    distinguir mayúsculas. Va antes de forms.ModelForm y después de EstiloBootstrap.

    Iteración 14 (D-075): con JavaScript, el campo se vuelve un selector buscable con las
    etiquetas que ya existen (las pide a `data-sugerencias`) y «crear al vuelo»
    (static/js/etiquetas.js);
    lo que se envía sigue siendo este texto con comas, así que sin JavaScript funciona igual."""

    ayuda_etiquetas = 'Separadas por comas; al escribir aparecen las que ya existen.'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['etiquetas_texto'] = forms.CharField(
            label='Etiquetas',
            required=False,
            max_length=500,
            help_text=self.ayuda_etiquetas,
            widget=forms.TextInput(
                attrs={
                    'data-etiquetas': '',
                    # Las que ya existen se piden al usarlo: la página no hace otra consulta.
                    'data-sugerencias': reverse_lazy('etiquetas:nombres'),
                    'data-maximo': MAXIMO_ETIQUETAS,
                    'data-largo': LARGO_ETIQUETA,
                    'autocomplete': 'off',
                }
            ),
        )
        if self.instance.pk:
            self.initial['etiquetas_texto'] = ', '.join(
                e.nombre for e in self.instance.etiquetas.all()
            )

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
        objeto = super().save(commit=commit)
        etiquetas = []
        for nombre in self.cleaned_data['etiquetas_texto']:
            existente = Etiqueta.objects.filter(nombre__iexact=nombre).first()
            etiquetas.append(existente or Etiqueta.objects.create(nombre=nombre))
        objeto.etiquetas.set(etiquetas)
        return objeto
