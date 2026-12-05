"""Piezas comunes de los formularios."""

from django import forms
from django.contrib.auth.forms import AuthenticationForm

# Clase de Bootstrap según el tipo de control.
CLASES_WIDGET = {
    forms.CheckboxInput: 'form-check-input',
    forms.Select: 'form-select',
    forms.SelectMultiple: 'form-select',
}
CLASE_POR_DEFECTO = 'form-control'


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
