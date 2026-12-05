"""D-016: formulario propio de componentes, con sus especificaciones, existencias y enlaces."""

from dataclasses import dataclass

from django import forms
from django.forms import inlineformset_factory

from core.formularios import EstiloBootstrap
from inventario.models import Categoria, Componente, Enlace, Especificacion, Existencia, Ubicacion

MAXIMO_FILAS = 50  # Por sección: la entrada siempre acotada


class FormularioComponente(EstiloBootstrap, forms.ModelForm):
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
            'activo',
        ]
        widgets = {
            'explicacion': forms.Textarea(attrs={'rows': 10}),
            'notas': forms.Textarea(attrs={'rows': 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Categorías en orden de árbol y con su ruta completa ("Sensores › Luz y color").
        self.fields['categoria'].choices = [('', 'Elija una categoría')] + (
            Categoria.en_orden_de_arbol()
        )


class FormularioEspecificacion(EstiloBootstrap, forms.ModelForm):
    class Meta:
        model = Especificacion
        fields = ['nombre', 'valor', 'unidad']


class FormularioExistencia(EstiloBootstrap, forms.ModelForm):
    class Meta:
        model = Existencia
        fields = ['ubicacion', 'estado', 'cantidad', 'nota']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['ubicacion'].choices = [('', 'Elija una ubicación')] + (
            Ubicacion.en_orden_de_arbol()
        )


class FormularioEnlace(EstiloBootstrap, forms.ModelForm):
    class Meta:
        model = Enlace
        fields = ['titulo', 'url']


class SinAyudaPorFila:
    """La ayuda va una sola vez, en la sección (Seccion.ayuda), y no repetida en cada fila."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            campo.help_text = ''


def _filas(modelo, formulario, extra):
    formulario = type(formulario.__name__, (SinAyudaPorFila, formulario), {})
    return inlineformset_factory(
        Componente,
        modelo,
        form=formulario,
        extra=extra,
        can_delete=True,
        max_num=MAXIMO_FILAS,
        validate_max=True,
        absolute_max=MAXIMO_FILAS,
    )


@dataclass(frozen=True)
class Seccion:
    """Una sección de filas del formulario: su prefijo es también el id de su <fieldset>."""

    prefijo: str
    titulo: str
    fila: str  # Nombre de una fila, para "Especificación 2"
    ayuda: str
    formset: type


SECCIONES = (
    Seccion(
        'especificaciones',
        'Especificaciones',
        'Especificación',
        'Por ejemplo: «Voltaje de operación», «3,3», «V».',
        _filas(Especificacion, FormularioEspecificacion, extra=3),
    ),
    Seccion(
        'existencias',
        'Cuántos hay y dónde',
        'Existencia',
        'Una fila por ubicación y estado. Disponible cuenta las nuevas y usadas.',
        _filas(Existencia, FormularioExistencia, extra=2),
    ),
    Seccion(
        'enlaces',
        'Enlaces',
        'Enlace',
        'Datasheet, documentación, tutoriales. Si falta https://, se agrega solo.',
        _filas(Enlace, FormularioEnlace, extra=2),
    ),
)


def formsets_de(componente, datos=None):
    """[(sección, formset)] del componente, vacíos (GET) o con los datos enviados (POST)."""
    return [(s, s.formset(datos, instance=componente, prefix=s.prefijo)) for s in SECCIONES]
