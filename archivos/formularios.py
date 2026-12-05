"""Formularios de adjuntos: subir uno nuevo y corregir sus datos."""

from django import forms
from django.conf import settings

from archivos.models import Adjunto
from archivos.revision import EXTENSIONES_ACEPTADAS, IMAGEN, ArchivoRechazado, revisar
from core.formularios import EstiloBootstrap

# image/* hace que el celular ofrezca la cámara o la galería, sin forzar ninguna (D-018).
ACEPTA = ','.join(['image/*', *(f'.{e}' for e in EXTENSIONES_ACEPTADAS)])


class FormularioAdjunto(EstiloBootstrap, forms.ModelForm):
    """Los datos de un adjunto ya guardado. El archivo no se cambia: se quita y se sube otro."""

    class Meta:
        model = Adjunto
        fields = ['titulo', 'tipo', 'texto_alternativo', 'publicable']

    def es_imagen(self):
        return self.instance.es_imagen

    def clean(self):
        datos = super().clean()
        # ACC-3: toda imagen necesita su texto alternativo.
        if self.es_imagen() and not datos.get('texto_alternativo'):
            self.add_error(
                'texto_alternativo',
                'Las imágenes necesitan un texto alternativo: describa qué muestra.',
            )
        return datos


class FormularioSubida(FormularioAdjunto):
    archivo = forms.FileField(
        label='Archivo',
        help_text=(
            f'Hasta {settings.ADJUNTOS_TAMANO_MAXIMO // (1024 * 1024)} MB. Se muestran fotos '
            '(JPG, PNG, WebP) y PDF; SVG, Fritzing, KiCad, ZIP y código quedan para descargar.'
        ),
        widget=forms.FileInput(attrs={'accept': ACEPTA}),
    )
    field_order = ['archivo', 'titulo', 'tipo', 'texto_alternativo', 'publicable']

    def __init__(self, *args, excedidos=frozenset(), **kwargs):
        super().__init__(*args, **kwargs)
        self.revisado = None
        if 'archivo' in excedidos:
            # El archivo se cortó al llegar (archivos/subidas.py): no está, y se dice por qué.
            megas = settings.ADJUNTOS_TAMANO_MAXIMO // (1024 * 1024)
            self.fields['archivo'].error_messages['required'] = (
                f'El archivo pesa más de {megas} MB.'
            )

    def es_imagen(self):
        return self.revisado is not None and self.revisado.forma == IMAGEN

    def clean_archivo(self):
        archivo = self.cleaned_data['archivo']
        try:
            self.revisado = revisar(
                archivo, archivo.name, archivo.size, settings.ADJUNTOS_TAMANO_MAXIMO
            )
        except ArchivoRechazado as error:
            raise forms.ValidationError(str(error)) from None
        return archivo
