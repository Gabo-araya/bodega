"""Búsqueda global (BUS-1, BUS-3, D-033): un texto en todo Bodega, agrupado por tipo.

Sin tildes ni mayúsculas (core.listas.contiene). Cada grupo muestra hasta LIMITE resultados y
avisa si hay más: la búsqueda global sirve para llegar rápido a algo, no para listar todo (para
eso están las listas con sus filtros). Los modelos se importan dentro de buscar(): core no
depende de las demás apps al cargarse.
"""

from dataclasses import dataclass

from django.db.models import CharField, Q, Value
from django.db.models.functions import Concat

from core import ayuda
from core.listas import contiene

LIMITE = 10
LARGO_MINIMO = 2  # Una letra encontraría casi todo


@dataclass
class Resultado:
    titulo: str
    url: str
    detalle: str = ''


@dataclass
class Grupo:
    titulo: str
    icono: str  # Bootstrap Icons, sin bi-
    resultados: list
    hay_mas: bool


def _grupo(titulo, icono, consulta, resultado):
    """Los primeros LIMITE de `consulta`, convertidos con `resultado(objeto)`; una consulta."""
    objetos = list(consulta[: LIMITE + 1])
    return Grupo(titulo, icono, [resultado(o) for o in objetos[:LIMITE]], len(objetos) > LIMITE)


def buscar(texto):
    """Los grupos con algún resultado, en un orden fijo."""
    from archivos.models import Adjunto
    from archivos.views import CON_DUENO
    from compras.models import LineaPedido, Pedido
    from inventario.models import Componente, Especificacion
    from proyectos.models import EntradaBitacora, Proyecto

    texto = ' '.join(texto.split())
    if len(texto) < LARGO_MINIMO:
        return []

    # Subconsultas: un join con las etiquetas repetiría el componente o el proyecto.
    con_etiqueta = contiene(texto, 'etiquetas__nombre')
    con_componente = LineaPedido.objects.filter(contiene(texto, 'componente__nombre'))
    # «3,3 V» o «3,3V»: el valor y la unidad se guardan aparte (BUS-3).
    especificaciones = Especificacion.objects.select_related('componente').annotate(
        completa=Concat(
            'nombre', Value(' '), 'valor', Value(' '), 'unidad', output_field=CharField()
        ),
        valor_y_unidad=Concat('valor', Value(' '), 'unidad', output_field=CharField()),
        pegada=Concat('valor', 'unidad', output_field=CharField()),
    )
    grupos = [
        _grupo(
            'Componentes',
            'box-seam',
            Componente.objects.select_related('categoria')
            .filter(
                contiene(texto, 'nombre', 'modelo', 'fabricante', 'resumen', 'explicacion', 'notas')
                | Q(pk__in=Componente.objects.filter(con_etiqueta).values('pk'))
            )
            .order_by('-activo', 'nombre'),
            lambda c: Resultado(
                c.nombre,
                c.get_absolute_url(),
                ' · '.join(
                    filter(None, [c.modelo, str(c.categoria), '' if c.activo else 'inactivo'])
                ),
            ),
        ),
        _grupo(
            'Especificaciones',
            'sliders',
            especificaciones.filter(
                contiene(texto, 'completa', 'valor_y_unidad', 'pegada')
            ).order_by('componente__nombre', 'orden'),
            lambda e: Resultado(
                e.componente.nombre,
                e.componente.get_absolute_url(),
                f'{e.nombre}: {e.valor} {e.unidad}'.strip(),
            ),
        ),
        _grupo(
            'Proyectos',
            'tools',
            Proyecto.objects.filter(
                contiene(texto, 'nombre', 'resumen', 'descripcion')
                | Q(pk__in=Proyecto.objects.filter(con_etiqueta).values('pk'))
            ).order_by('-modificado'),
            lambda p: Resultado(p.nombre, p.get_absolute_url(), p.get_estado_display()),
        ),
        _grupo(
            'Bitácora',
            'journal-text',
            EntradaBitacora.objects.select_related('proyecto').filter(
                contiene(texto, 'titulo', 'texto', 'sintoma', 'causa', 'solucion')
            ),
            lambda e: Resultado(
                str(e), e.get_absolute_url(), f'{e.get_tipo_display()} en {e.proyecto.nombre}'
            ),
        ),
        _grupo(
            'Pedidos',
            'cart',
            Pedido.objects.select_related('tienda')
            .filter(
                contiene(texto, 'numero_orden', 'vendedor', 'nota', 'tienda__nombre')
                # Subconsulta: un join con las líneas repetiría el pedido.
                | Q(pk__in=con_componente.values('pedido'))
            )
            .order_by('-fecha_compra'),
            lambda p: Resultado(str(p), p.get_absolute_url(), p.get_estado_display()),
        ),
        _grupo(
            'Archivos',
            'paperclip',
            Adjunto.objects.select_related(*CON_DUENO)
            .filter(contiene(texto, 'titulo', 'texto_alternativo'))
            .order_by('titulo'),
            lambda a: Resultado(a.titulo, a.url_dueno(), f'{a.get_tipo_display()} de {a.dueno}'),
        ),
    ]
    # D-068: la ayuda, sin base de datos (core/ayuda.py).
    temas = ayuda.buscar(texto)
    grupos.append(
        Grupo(
            'Ayuda',
            'question-circle',
            [Resultado(t.titulo, t.get_absolute_url(), f) for t, f in temas[:LIMITE]],
            len(temas) > LIMITE,
        )
    )
    return [g for g in grupos if g.resultados]
