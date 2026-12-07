"""D-016: formulario propio de componentes, con sus especificaciones, existencias y enlaces."""

from functools import partial

from django import forms

from core.editor_markdown import EditorMarkdown
from core.filas import MAXIMO_FILAS, ConOrden, Seccion, filas
from core.formularios import ConEtiquetas, EstiloBootstrap, buscable
from inventario.config import crear_al_vuelo
from inventario.models import (
    Categoria,
    Componente,
    Enlace,
    Especificacion,
    Existencia,
    MotivoAjuste,
    Ubicacion,
)

__all__ = ['MAXIMO_FILAS', 'SECCIONES', 'FormularioComponente', 'elegir_componente']


def elegir_componente(campo, incluir=()):
    """Prepara el campo de un componente en otro formulario (línea de pedido, material): los
    activos y, aunque estén desactivados, los de `incluir` (los que la fila ya tenía)."""
    activos = Componente.objects.filter(activo=True)
    if incluir:
        activos = activos | Componente.objects.filter(pk__in=incluir)
    campo.queryset = activos.order_by('nombre')
    campo.empty_label = 'Elija un componente'
    campo.label_from_instance = lambda c: f'{c.nombre} ({c.modelo})' if c.modelo else c.nombre
    buscable(campo)


def _nombre_de_foto(adjunto, componente_id):
    """D-065: en la lista de fotos, de dónde viene cada una."""
    if adjunto.ubicacion_id:
        return f'{adjunto.titulo} (de la ubicación {adjunto.ubicacion.nombre})'
    if adjunto.componente_id != componente_id:
        return f'{adjunto.titulo} (de {adjunto.componente.nombre})'
    return adjunto.titulo


class FormularioComponente(EstiloBootstrap, ConEtiquetas, forms.ModelForm):
    class Meta:
        model = Componente
        fields = [
            'nombre',
            'modelo',
            'categoria',
            'fabricante',
            'resumen',
            'explicacion',
            'notas',
            'cantidad_minima',
            'activo',
            'foto',
        ]
        widgets = {
            # D-076: con barra de formato y vista previa.
            'explicacion': EditorMarkdown(attrs={'rows': 10}),
            'notas': EditorMarkdown(attrs={'rows': 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Categorías en orden de árbol y con su ruta completa ("Sensores › Luz y color").
        self.fields['categoria'].choices = [('', 'Elija una categoría')] + (
            Categoria.en_orden_de_arbol()
        )
        buscable(self.fields['categoria'])
        crear_al_vuelo(self.fields['categoria'], 'categorias')
        # D-057: como la portada de un proyecto (D-023), solo si hay fotos que elegir: las suyas
        # y las de otros componentes que usa y de sus ubicaciones (D-065).
        fotos = self.instance.fotos_elegibles()
        if fotos.exists():
            foto = self.fields['foto']
            foto.queryset = fotos
            foto.empty_label = 'La primera de sus fotos'
            foto.label_from_instance = partial(_nombre_de_foto, componente_id=self.instance.pk)
            foto.help_text = (
                'La que se ve en la lista del inventario, para reconocerlo. Puede ser suya, de '
                'otro componente que usa o de una ubicación donde está.'
            )
        else:
            del self.fields['foto']  # Uno nuevo, o sin fotos, no tiene de dónde elegir


class FormularioEspecificacion(ConOrden, EstiloBootstrap, forms.ModelForm):
    padre = 'componente'

    class Meta:
        model = Especificacion
        fields = ['nombre', 'valor', 'unidad', 'orden']


class FormularioExistencia(EstiloBootstrap, forms.ModelForm):
    class Meta:
        model = Existencia
        fields = ['ubicacion', 'estado', 'cantidad', 'nota']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['ubicacion'].choices = [('', 'Elija una ubicación')] + (
            Ubicacion.en_orden_de_arbol()
        )
        buscable(self.fields['ubicacion'])
        crear_al_vuelo(self.fields['ubicacion'], 'ubicaciones')


class FormularioEnlace(EstiloBootstrap, forms.ModelForm):
    class Meta:
        model = Enlace
        fields = ['titulo', 'url']


SECCIONES = (
    Seccion(
        'especificaciones',
        'Especificaciones',
        'Especificación',
        'Por ejemplo: «Voltaje de operación», «3,3», «V».',
        filas(Componente, Especificacion, FormularioEspecificacion, extra=3),
        ordenable=True,
    ),
    Seccion(
        'existencias',
        'Cuántos hay y dónde',
        'Existencia',
        'Una fila por ubicación y estado. Disponible cuenta las nuevas y usadas.',
        filas(Componente, Existencia, FormularioExistencia, extra=2),
    ),
    Seccion(
        'enlaces',
        'Enlaces',
        'Enlace',
        'Datasheet, documentación, tutoriales. Si falta https://, se agrega solo.',
        filas(Componente, Enlace, FormularioEnlace, extra=2),
    ),
)


SALEN, ENTRAN = 'salen', 'entran'


class FormularioAjuste(EstiloBootstrap, forms.Form):
    """INV-5: cuántas salen o entran de una existencia, y por qué. Con «salen/entran» en vez de
    un número negativo, que es fácil de escribir mal y difícil de leer en voz alta."""

    sentido = forms.ChoiceField(
        label='¿Salen o entran?', choices=[(SALEN, 'Salen'), (ENTRAN, 'Entran')], initial=SALEN
    )
    cantidad = forms.IntegerField(label='Cantidad', min_value=1)
    motivo = forms.ChoiceField(
        label='Motivo',
        choices=[('', 'Elija un motivo')]
        + [c for c in MotivoAjuste.choices if c[0] != MotivoAjuste.INSTALADO],
    )
    nota = forms.CharField(
        label='Nota',
        max_length=200,
        required=False,
        help_text='Opcional, salvo con «Otro». Ej.: se quemó al conectarlo a 12 V.',
    )

    def clean(self):
        datos = super().clean()
        if datos.get('motivo') == MotivoAjuste.OTRO and not datos.get('nota'):
            self.add_error('nota', 'Con el motivo «Otro», cuente qué pasó.')
        return datos

    @property
    def diferencia(self):
        cantidad = self.cleaned_data['cantidad']
        return -cantidad if self.cleaned_data['sentido'] == SALEN else cantidad


class FormularioDocumento(EstiloBootstrap, forms.Form):
    """DOC-8, D-046: usar un documento (o una foto, D-065) de otro componente."""

    documento = forms.ModelChoiceField(
        queryset=None,
        label='Archivo',
        empty_label='Elija un archivo',
        help_text='Se usa el mismo archivo, sin copiarlo. Cada opción dice de qué componente es.',
    )

    def __init__(self, *args, opciones, **kwargs):
        super().__init__(*args, **kwargs)
        campo = self.fields['documento']
        campo.queryset = opciones
        buscable(campo)  # Con fotos, la lista crece
        campo.label_from_instance = lambda a: (
            f'{a.componente.nombre}: {a.titulo} ({a.get_tipo_display().lower()})'
        )
