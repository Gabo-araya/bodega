"""Búsqueda global (BUS-1, BUS-3, D-033): un texto en todo Bodega, agrupado por tipo.

Sin tildes ni mayúsculas (core.listas.contiene). Cada grupo muestra hasta LIMITE resultados y
avisa si hay más: la búsqueda global sirve para llegar rápido a algo, no para listar todo (para
eso están las listas con sus filtros). Los modelos se importan dentro de buscar(): core no
depende de las demás apps al cargarse.
"""

from dataclasses import dataclass

from django.db.models import CharField, Count, Q, Value
from django.db.models.functions import Concat
from django.urls import reverse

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


def _objetivos_y_tareas(objetivos, tareas):
    """Resultados de objetivos y de tareas, que se ven en la pestaña Objetivos del proyecto."""
    resultados = [
        Resultado(
            o.texto,
            reverse('proyectos:objetivos', args=[o.proyecto_id]),
            f'Objetivo de {o.proyecto.nombre} · {o.get_estado_display().lower()}',
        )
        for o in objetivos[: LIMITE + 1]
    ] + [
        Resultado(
            t.titulo,
            reverse('proyectos:objetivos', args=[t.proyecto_id]),
            f'Tarea de {t.proyecto.nombre} · {t.get_estado_display().lower()}',
        )
        for t in tareas[: LIMITE + 1]
    ]
    return sorted(resultados, key=lambda r: r.titulo.lower())


def _plural(n, singular, plural):
    return f'{n} {singular if n == 1 else plural}'


def _filtrada(nombre_url, **filtro):
    """Una lista con un filtro: `/inventario/?categoria=3`."""
    clave, valor = next(iter(filtro.items()))
    return f'{reverse(nombre_url)}?{clave}={valor}'


def buscar(texto):
    """Los grupos con algún resultado, en un orden fijo: lo del inventario, lo de los proyectos,
    lo de las compras, los archivos y la ayuda."""
    from archivos.models import Adjunto
    from archivos.views import CON_DUENO
    from compras.models import LineaPedido, Pedido, Tienda
    from core.models import Etiqueta
    from inventario.models import Categoria, Componente, Especificacion, Ubicacion
    from proyectos.models import EntradaBitacora, Objetivo, Proyecto, Tarea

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
    # Iteración 14: la ruta de categorías y ubicaciones sin una consulta por cada padre; el árbol
    # se lee una vez y solo si hay alguna que mostrar.
    rutas = {}

    def ruta(modelo, pk):
        if modelo not in rutas:
            rutas[modelo] = dict(modelo.en_orden_de_arbol())
        return rutas[modelo][pk]

    # Iteración 14: también por sus enlaces y por la nota de una existencia («en la bolsa roja»).
    con_enlace_o_nota = Q(
        pk__in=Componente.objects.filter(
            contiene(texto, 'enlaces__titulo') | contiene(texto, 'existencias__nota')
        ).values('pk')
    )
    grupos = [
        _grupo(
            'Componentes',
            'box-seam',
            Componente.objects.select_related('categoria')
            .filter(
                contiene(texto, 'nombre', 'modelo', 'fabricante', 'resumen', 'explicacion', 'notas')
                | Q(pk__in=Componente.objects.filter(con_etiqueta).values('pk'))
                | con_enlace_o_nota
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
        # Iteración 14: lo que faltaba. Cada uno lleva a donde se ve lo que contiene.
        _grupo(
            'Ubicaciones',
            'geo-alt',
            Ubicacion.objects.filter(contiene(texto, 'nombre', 'descripcion')).order_by('nombre'),
            lambda u: Resultado(
                ruta(Ubicacion, u.pk),
                u.url_contenido(),
                u.descripcion or 'Ver qué hay',
            ),
        ),
        _grupo(
            'Categorías',
            'diagram-3',
            Categoria.objects.annotate(n=Count('componentes'))
            .filter(contiene(texto, 'nombre'))
            .order_by('nombre'),
            lambda c: Resultado(
                ruta(Categoria, c.pk),
                _filtrada('inventario:lista', categoria=c.pk),
                _plural(c.n, 'componente', 'componentes'),
            ),
        ),
        _grupo(
            'Etiquetas',
            'tag',
            Etiqueta.objects.annotate(
                n_componentes=Count('componentes', distinct=True),
                n_proyectos=Count('proyectos', distinct=True),
            )
            .filter(contiene(texto, 'nombre'))
            .order_by('nombre'),
            lambda e: Resultado(
                e.nombre,
                _filtrada('inventario:lista', etiqueta=e.pk),
                ' · '.join(
                    [
                        _plural(e.n_componentes, 'componente', 'componentes'),
                        _plural(e.n_proyectos, 'proyecto', 'proyectos'),
                    ]
                ),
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
            'Objetivos y tareas',
            'bullseye',
            # Dos modelos en un grupo: se juntan y ordenan en Python (a lo más 2 × LIMITE + 2).
            _objetivos_y_tareas(
                Objetivo.objects.select_related('proyecto').filter(
                    contiene(texto, 'texto', 'nota_resultado')
                ),
                Tarea.objects.select_related('proyecto').filter(
                    contiene(texto, 'titulo', 'detalle')
                ),
            ),
            lambda r: r,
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
            'Tiendas',
            'shop',
            Tienda.objects.annotate(n=Count('pedidos'))
            .filter(contiene(texto, 'nombre'))
            .order_by('nombre'),
            lambda t: Resultado(
                t.nombre, _filtrada('compras:lista', tienda=t.pk), _plural(t.n, 'pedido', 'pedidos')
            ),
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
