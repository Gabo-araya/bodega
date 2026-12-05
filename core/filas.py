"""Formularios con secciones de filas (formsets): una ficha arriba y sus filas abajo (D-016).

Lo usan el formulario de componentes y el de pedidos. Funciona sin JavaScript: filas vacías de
sobra y "Guardar y seguir editando". Todo o nada: con un error en cualquier parte no se guarda
nada, y se ven todos los errores a la vez. La plantilla es templates/parciales/filas.html.
"""

from dataclasses import dataclass

from django.db import transaction
from django.forms import BaseInlineFormSet, inlineformset_factory

MAXIMO_FILAS = 50  # Por sección: la entrada siempre acotada
BOTON_SEGUIR = 'seguir'  # name del botón "Guardar y seguir editando"


class SinAyudaPorFila:
    """La ayuda va una sola vez, en la sección (Seccion.ayuda), y no repetida en cada fila."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            campo.help_text = ''


def filas(padre, modelo, formulario, extra, formset=BaseInlineFormSet):
    formulario = type(formulario.__name__, (SinAyudaPorFila, formulario), {})
    return inlineformset_factory(
        padre,
        modelo,
        form=formulario,
        formset=formset,
        extra=extra,
        can_delete=True,
        max_num=MAXIMO_FILAS,
        validate_max=True,
        absolute_max=MAXIMO_FILAS,
    )


@dataclass(frozen=True)
class Seccion:
    """Una sección de filas: su prefijo es también el id de su <fieldset>."""

    prefijo: str
    titulo: str
    fila: str  # Nombre de una fila, para "Especificación 2"
    ayuda: str
    formset: type
    columnas: str = 'col-12 col-md'  # Clases de la columna de cada campo de una fila


@dataclass(frozen=True)
class SeccionEnUso:
    seccion: Seccion
    formset: object
    aviso: str = ''  # HTML ya escapado (format_html): p. ej., "no hay ubicaciones"


def formsets_de(secciones, instancia, datos=None, avisos=None, iniciales=None):
    """Las secciones con sus formsets, vacíos (GET) o con los datos enviados (POST).

    `iniciales`: {prefijo: [valores de cada fila nueva]}, solo en GET (p. ej., un pedido armado
    desde "por comprar"). En POST no se pasan: Django compara lo enviado con lo inicial para
    saber si una fila cambió, y una fila propuesta y no tocada se ignoraría.
    """
    avisos, iniciales = avisos or {}, iniciales or {}
    en_uso = []
    for s in secciones:
        inicial = iniciales.get(s.prefijo) if datos is None else None
        formset = s.formset(datos, instance=instancia, prefix=s.prefijo, initial=inicial)
        if inicial:
            formset.extra = max(formset.extra, len(inicial) + 1)  # Las propuestas y una vacía
        en_uso.append(SeccionEnUso(s, formset, avisos.get(s.prefijo, '')))
    return en_uso


def guardar(formulario, secciones):
    """Valida la ficha y todas las filas; si todo es válido, guarda en una transacción.

    Devuelve el objeto guardado, o None si hay errores.
    """
    # Sin cortocircuito: así se ven todos los errores a la vez.
    validos = [formulario.is_valid()] + [s.formset.is_valid() for s in secciones]
    if not all(validos):
        return None
    with transaction.atomic():
        objeto = formulario.save()
        for s in secciones:
            s.formset.instance = objeto
            s.formset.save()
    return objeto


def seguir_editando(request):
    return BOTON_SEGUIR in request.POST


def contexto(formulario, secciones, enviado):
    """Lo que necesitan parciales/resumen_errores.html y parciales/filas.html."""
    con_errores = [s.seccion for s in secciones if enviado and not s.formset.is_valid()]
    return {
        'formulario': formulario,
        'secciones': secciones,
        'secciones_con_errores': [(s.prefijo, s.titulo) for s in con_errores],
        'boton_seguir': BOTON_SEGUIR,
    }
