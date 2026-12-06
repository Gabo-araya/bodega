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


class RevisaArchivo:
    """Revisa el campo `archivo` con archivos.revision y deja el resultado en `revisado`.

    `excedidos` (archivos.subidas.excedidos): si el archivo se cortó al llegar por pesar
    demasiado, no está, y el error dice por qué, aunque el campo sea opcional.
    """

    def __init__(self, *args, excedidos=frozenset(), **kwargs):
        super().__init__(*args, **kwargs)
        self.revisado = None
        if 'archivo' in excedidos:
            megas = settings.ADJUNTOS_TAMANO_MAXIMO // (1024 * 1024)
            campo = self.fields['archivo']
            campo.required = True
            campo.error_messages['required'] = f'El archivo pesa más de {megas} MB.'

    def clean_archivo(self):
        archivo = self.cleaned_data['archivo']
        if not archivo:
            return archivo
        try:
            self.revisado = revisar(
                archivo, archivo.name, archivo.size, settings.ADJUNTOS_TAMANO_MAXIMO
            )
        except ArchivoRechazado as error:
            raise forms.ValidationError(str(error)) from None
        return archivo


class FormularioSubida(RevisaArchivo, FormularioAdjunto):
    archivo = forms.FileField(
        label='Archivo',
        help_text=(
            f'Hasta {settings.ADJUNTOS_TAMANO_MAXIMO // (1024 * 1024)} MB. Se muestran fotos '
            '(JPG, PNG, WebP), PDF y Markdown (formateado); SVG, Fritzing, KiCad, ZIP y código '
            'quedan para descargar.'
        ),
        # data-soltar: se puede arrastrar a la página y llena el título (soltar_archivo.js).
        widget=forms.FileInput(attrs={'accept': ACEPTA, 'data-soltar': 'id_titulo'}),
    )
    field_order = ['archivo', 'titulo', 'tipo', 'texto_alternativo', 'publicable']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # D-058: lo nuevo llega marcado como publicable; se desmarca lo que no debe salir.
        self.fields['publicable'].initial = True
        # D-064: el texto alternativo copia el título mientras no se escriba otro
        # (static/js/alternativo.js); sin JavaScript, clean_texto_alternativo hace lo mismo.
        alternativo = self.fields['texto_alternativo']
        alternativo.widget.attrs['data-alternativo-de'] = 'id_titulo'
        alternativo.help_text = (
            'Qué muestra la imagen, para quien no la ve. Se completa con el título: '
            'corríjalo si la imagen muestra algo más.'
        )

    def clean_texto_alternativo(self):
        """D-064: una imagen sin texto alternativo toma su título (ya limpio: va antes)."""
        texto = self.cleaned_data['texto_alternativo']
        if not texto and self.es_imagen():
            return self.cleaned_data.get('titulo', '')
        return texto

    def es_imagen(self):
        return self.revisado is not None and self.revisado.forma == IMAGEN
