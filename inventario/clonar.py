"""Clonar un componente (D-051): «Nuevo componente» con la ficha de otro ya escrita.

Nada se guarda hasta que se envía el formulario. Se copian la ficha, las etiquetas, las
especificaciones y los enlaces; los documentos se ofrecen para usarlos sin copiarlos (DOC-8,
D-046). No se copian las existencias, las fotos ni las compras: son de cada pieza.
"""

from django import forms
from django.db.models import Q

from archivos.models import Adjunto
from archivos.revision import IMAGEN
from core.formularios import EstiloBootstrap
from inventario.models import Componente

CAMPOS = ['modelo', 'categoria', 'fabricante', 'resumen', 'explicacion', 'notas']
LARGO_NOMBRE = Componente._meta.get_field('nombre').max_length
SUFIJO = ' (copia)'


def iniciales(original):
    """(inicial de la ficha, {prefijo: filas iniciales}) para FormularioComponente y sus filas."""
    ficha = {campo: getattr(original, f'{campo}_id' if campo == 'categoria' else campo)
             for campo in CAMPOS}  # fmt: skip
    ficha['nombre'] = original.nombre[: LARGO_NOMBRE - len(SUFIJO)] + SUFIJO
    ficha['cantidad_minima'] = original.cantidad_minima
    ficha['etiquetas_texto'] = ', '.join(e.nombre for e in original.etiquetas.all())
    filas = {
        'especificaciones': list(original.especificaciones.values('nombre', 'valor', 'unidad')),
        'enlaces': list(original.enlaces.values('titulo', 'url')),
        # Pedido del usuario (iteración 13): sus ubicaciones ya elegidas, sin cantidad; las que
        # no reciban una cantidad no se guardan (core/filas.py).
        'existencias': [
            {'ubicacion': pk}
            for pk in dict.fromkeys(
                original.existencias.order_by('pk').values_list('ubicacion_id', flat=True)
            )
        ],
    }
    return ficha, filas


def documentos(original):
    """Los documentos que el original tiene o usa: los que la copia puede usar también."""
    usados = Componente.documentos_compartidos.through.objects.filter(componente=original)
    return (
        Adjunto.objects.filter(Q(componente=original) | Q(pk__in=usados.values('adjunto')))
        .exclude(forma=IMAGEN)
        .select_related('componente')
        .order_by('titulo')
    )


class FormularioDocumentosDelOriginal(EstiloBootstrap, forms.Form):
    documentos = forms.ModelMultipleChoiceField(
        queryset=None,
        required=False,
        widget=forms.CheckboxSelectMultiple,
        help_text='Se usan los mismos archivos, sin copiarlos.',
    )

    def __init__(self, *args, original, **kwargs):
        super().__init__(*args, **kwargs)
        campo = self.fields['documentos']
        campo.queryset = documentos(original)
        campo.label = f'Documentos de «{original.nombre}» que también usa'
        campo.label_from_instance = lambda a: f'{a.titulo} ({a.get_tipo_display().lower()})'
        if not self.is_bound:
            self.initial['documentos'] = list(campo.queryset)  # Todos marcados
