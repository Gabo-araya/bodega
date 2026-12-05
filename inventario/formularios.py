"""D-016: formulario propio de componentes, con sus especificaciones, existencias y enlaces."""

from django import forms

from core.filas import MAXIMO_FILAS, Seccion, filas
from core.formularios import EstiloBootstrap
from inventario.models import Categoria, Componente, Enlace, Especificacion, Existencia, Ubicacion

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
            'cantidad_minima',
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


SECCIONES = (
    Seccion(
        'especificaciones',
        'Especificaciones',
        'Especificación',
        'Por ejemplo: «Voltaje de operación», «3,3», «V».',
        filas(Componente, Especificacion, FormularioEspecificacion, extra=3),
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
