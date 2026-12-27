"""Las herramientas de lectura de la API (iteración 13, paso 2; D-069).

Usan los mismos filtros, cálculos y búsqueda que las páginas: lo que el agente lee es lo que ve
una persona. Cada respuesta trae la `url` de la página, para que el agente la pueda citar.
"""

from django.db.models import Prefetch

from agentes.api import HERRAMIENTAS, MAXIMO, ErrorApi, _lista, _obtener, _url, herramienta
from core import ayuda, busqueda
from core.listas import valores_de_filtros

# --- Para convertir a JSON ---


def _existencia(e):
    return {
        'existencia_id': e.pk,  # Para ajustar (paso 4)
        'ubicacion': e.ubicacion.ruta,
        'ubicacion_id': e.ubicacion_id,
        'cantidad': e.cantidad,
        'estado': e.get_estado_display(),
    }


def _componente(request, c):
    """Lo de la lista: con `con_cantidades()` y las existencias precargadas."""
    return {
        'id': c.pk,
        'nombre': c.nombre,
        'modelo': c.modelo,
        'categoria': c.categoria.ruta if c.categoria_id else '',
        'disponible': c.disponible,
        'total': c.total,
        'donde': [_existencia(e) for e in c.existencias.all()],
        'url': _url(request, c),
    }


def _pedido(request, p):
    return {
        'id': p.pk,
        'pedido': str(p),
        'tienda': p.tienda.nombre,
        'estado': p.get_estado_display(),
        'fecha_compra': p.fecha_compra.isoformat(),
        'numero_orden': p.numero_orden,
        'lineas': [
            {
                'componente': linea.componente.nombre,
                'componente_id': linea.componente_id,
                'cantidad': linea.cantidad,
                'variante': linea.variante,
            }
            for linea in p.lineas.all()
        ],
        'url': _url(request, p),
    }


def _con_etiqueta_por_nombre(request):
    """Iteración 14: `etiqueta` puede ser su id o su nombre (sin distinguir mayúsculas); el
    agente suele saber el nombre. Devuelve los parámetros con el id."""
    from core.models import Etiqueta

    parametros = request.GET.copy()
    valor = parametros.get('etiqueta', '').replace('\x00', '').strip()
    if valor and not valor.isdigit():
        e = Etiqueta.objects.filter(nombre__iexact=' '.join(valor.split())).first()
        if e is None:
            raise ErrorApi(404, f'No existe la etiqueta «{valor}». Vea la herramienta etiquetas.')
        parametros['etiqueta'] = str(e.pk)
    return parametros


def _url_ubicacion(request, u):
    """D-070: lo que hay ahí (el inventario filtrado por ella), no su página de Config."""
    return request.build_absolute_uri(u.url_contenido())


# --- Herramientas ---


@herramienta('indice', '/api/v1/', 'Las herramientas de esta API.')
def indice(request):
    token = request.token_agente
    datos = {
        # Paso 5: el servidor MCP ofrece las de escritura solo si el token puede escribir.
        'token': {'nombre': token.nombre, 'permiso': token.permiso},
        'herramientas': [
            {'nombre': n, 'metodo': m, 'ejemplo': e, 'descripcion': d}
            for n, (m, e, d) in HERRAMIENTAS.items()
        ],
    }
    return datos, f'{len(HERRAMIENTAS)} herramientas'


@herramienta(
    'buscar',
    '/api/v1/buscar/?q=esp32',
    'Busca en todo Bodega (componentes, especificaciones, proyectos, bitácora, pedidos, '
    'archivos y la ayuda), sin importar tildes ni mayúsculas.',
)
def buscar(request):
    texto = request.GET.get('q', '').strip()
    if len(texto) < busqueda.LARGO_MINIMO:
        raise ErrorApi(400, 'Escriba al menos dos letras en «q».')
    grupos = busqueda.buscar(texto)
    datos = {
        'q': texto,
        'grupos': [
            {
                'grupo': g.titulo,
                'hay_mas': g.hay_mas,
                'resultados': [
                    {
                        'titulo': r.titulo,
                        'detalle': r.detalle,
                        'url': request.build_absolute_uri(r.url),
                    }
                    for r in g.resultados
                ],
            }
            for g in grupos
        ],
    }
    return datos, f'{sum(len(g.resultados) for g in grupos)} resultados'


@herramienta(
    'componentes',
    '/api/v1/componentes/?q=rele&ubicacion=3&stock=pocos',
    'Lista componentes activos con cuántos hay y dónde. Filtros: q (texto), categoria (id), '
    'ubicacion (id, incluye lo de adentro), etiqueta (id o nombre), stock (con, sin, pocos).',
)
def componentes(request):
    from inventario.filtros import FiltrosInventario, filtrar_componentes

    filtros = FiltrosInventario(_con_etiqueta_por_nombre(request))
    if not filtros.is_valid():
        raise ErrorApi(400, f'Filtros inválidos: {", ".join(filtros.errors)}.')
    lista, hay_mas = _lista(
        filtrar_componentes(valores_de_filtros(filtros)), lambda c: _componente(request, c)
    )
    return {'componentes': lista, 'hay_mas': hay_mas}, f'{len(lista)} componentes'


@herramienta(
    'componente',
    '/api/v1/componentes/1/',
    'La ficha de un componente: cantidades por ubicación, especificaciones, archivos, '
    'equivalentes, compras, proyectos que lo usan, explicación y notas.',
)
def componente(request, pk):
    from compras.models import LineaPedido
    from inventario import documentos, equivalentes
    from inventario.models import Componente, Existencia

    c = _obtener(
        Componente.objects.con_cantidades()
        .select_related('categoria__padre__padre', 'por_comprar')
        .prefetch_related(
            Prefetch('existencias', Existencia.objects.select_related('ubicacion__padre__padre')),
            'especificaciones',
            'enlaces',
            'etiquetas',
            'materiales__proyecto',
            Prefetch(
                'compras',
                LineaPedido.objects.select_related('pedido__tienda').order_by(
                    '-pedido__fecha_compra'
                ),
            ),
        ),
        pk,
        'el componente',
    )
    propios, compartidos, de_ubicaciones = documentos.de(c)
    datos = _componente(request, c) | {
        'activo': c.activo,
        'fabricante': c.fabricante,
        'resumen': c.resumen,
        'asignado': c.asignado,
        'cantidad_minima': c.cantidad_minima,
        'por_comprar': c.por_comprar.cantidad if hasattr(c, 'por_comprar') else 0,
        'etiquetas': [e.nombre for e in c.etiquetas.all()],
        'especificaciones': [
            {'nombre': e.nombre, 'valor': e.valor, 'unidad': e.unidad}
            for e in c.especificaciones.all()
        ],
        'enlaces': [{'titulo': e.titulo, 'url': e.url} for e in c.enlaces.all()],
        'archivos': [
            {
                'titulo': a.titulo,
                'tipo': a.get_tipo_display(),
                'formato': a.extension,
                'url': request.build_absolute_uri(a.url_lectura() or a.url_descarga()),
                'de': 'propio'
                if a in propios
                else 'otro componente'
                if a in compartidos
                else f'ubicación {a.ubicacion.nombre}',
            }
            for a in [*propios, *compartidos, *de_ubicaciones]
        ],
        'equivalentes': [
            {'id': p.otro.pk, 'nombre': p.otro.nombre, 'disponible': p.otro.disponible}
            for p in equivalentes.de(c)
        ],
        'compras': [
            {
                'pedido': str(linea.pedido),
                'cantidad': linea.cantidad,
                'precio_unitario': str(linea.precio_unitario),
                'moneda': linea.pedido.moneda,
                'estado': linea.pedido.get_estado_display(),
            }
            for linea in list(c.compras.all())[:10]
        ],
        'en_proyectos': [
            {
                'proyecto': m.proyecto.nombre,
                'proyecto_id': m.proyecto_id,
                'cantidad': m.cantidad,
                'situacion': m.get_situacion_display(),
            }
            for m in c.materiales.all()
        ],
        'explicacion': c.explicacion,
        'notas': c.notas,
    }
    return datos, c.nombre


@herramienta(
    'ubicaciones',
    '/api/v1/ubicaciones/?q=caja',
    'Las ubicaciones en el orden del árbol, con cuántos componentes distintos y cuántas unidades '
    'tiene cada una, contando lo que está dentro de ella. Filtro: q.',
)
def ubicaciones(request):
    from inventario.filtros import filtrar_ubicaciones

    lista = filtrar_ubicaciones({'q': request.GET.get('q', '').strip(), 'dentro': None})
    datos = [
        {
            'id': u.pk,
            'ruta': u.ruta_completa,
            'descripcion': u.descripcion,
            'componentes': u.componentes_n,  # Distintos, con lo de adentro (D-071)
            'unidades': u.unidades,
            'url': _url_ubicacion(request, u),
        }
        for u in lista[:MAXIMO]
    ]
    return {'ubicaciones': datos, 'hay_mas': len(lista) > MAXIMO}, f'{len(datos)} ubicaciones'


@herramienta(
    'ubicacion',
    '/api/v1/ubicaciones/3/',
    'Qué hay en una ubicación, incluyendo lo que está dentro de ella.',
)
def ubicacion(request, pk):
    from inventario.models import Existencia, Ubicacion

    u = _obtener(Ubicacion.objects.all(), pk, 'la ubicación')
    existencias = (
        Existencia.objects.filter(ubicacion__in=Ubicacion.con_descendientes(pk))
        .select_related('componente', 'ubicacion__padre__padre')
        .order_by('componente__nombre', 'pk')
    )
    contenido, hay_mas = _lista(
        existencias,
        lambda e: (
            {'componente': e.componente.nombre, 'componente_id': e.componente_id} | _existencia(e)
        ),
    )
    datos = {
        'id': u.pk,
        'ruta': u.ruta,
        'descripcion': u.descripcion,
        'contenido': contenido,
        'hay_mas': hay_mas,
        'url': _url_ubicacion(request, u),
    }
    return datos, f'{u.ruta}: {len(contenido)} existencias'


@herramienta(
    'por_comprar',
    '/api/v1/por-comprar/',
    'Lo que hay que comprar: lo anotado y lo que falta para los proyectos y los mínimos, con '
    'cuánto comprar y por qué.',
)
def por_comprar(request):
    from proyectos.servicios import lista_de_compras

    filas = lista_de_compras()
    datos = [
        {
            'componente': f.componente.nombre,
            'componente_id': f.componente.pk,
            'comprar': f.comprar,
            'anotado': f.anotado,
            'para_proyectos': [{'proyecto': p.nombre, 'cantidad': n} for p, n in f.proyectos],
            'minimo': f.minimo,
            'disponible': f.componente.disponible,
            'ultima_compra': str(f.ultima_compra.pedido) if f.ultima_compra else None,
        }
        for f in filas[:MAXIMO]
    ]
    return {'por_comprar': datos, 'hay_mas': len(filas) > MAXIMO}, f'{len(datos)} por comprar'


@herramienta(
    'pedidos',
    '/api/v1/pedidos/?todos=1',
    'Los pedidos por recibir (pedidos, en camino o con problemas), con sus líneas. Con todos=1, '
    'también los recibidos y cancelados.',
)
def pedidos(request):
    from compras.models import ESTADOS_POR_RECIBIR, Pedido

    consulta = Pedido.objects.select_related('tienda').prefetch_related('lineas__componente')
    if request.GET.get('todos') != '1':
        consulta = consulta.filter(estado__in=ESTADOS_POR_RECIBIR)
    lista, hay_mas = _lista(consulta, lambda p: _pedido(request, p))
    return {'pedidos': lista, 'hay_mas': hay_mas}, f'{len(lista)} pedidos'


@herramienta(
    'etiquetas',
    '/api/v1/etiquetas/',
    'Las etiquetas, comunes a componentes y proyectos, con cuántos de cada uno las llevan. Su '
    'nombre sirve como filtro etiqueta en componentes y proyectos.',
)
def etiquetas(request):
    from core.etiquetas import con_cuentas

    lista, hay_mas = _lista(
        con_cuentas().order_by('nombre'),
        lambda e: {
            'id': e.pk,
            'nombre': e.nombre,
            'componentes': e.n_componentes,
            'proyectos': e.n_proyectos,
            'url': _url(request, e),
        },
    )
    return {'etiquetas': lista, 'hay_mas': hay_mas}, f'{len(lista)} etiquetas'


@herramienta(
    'proyectos',
    '/api/v1/proyectos/?q=riego&estado=en_curso',
    'Los proyectos, los modificados más recientemente primero. Filtros: q, estado, etiqueta '
    '(id o nombre), armar (ahora, poco, mucho).',
)
def proyectos(request):
    from proyectos.filtros import FiltrosProyectos, filtrar_proyectos

    filtros = FiltrosProyectos(_con_etiqueta_por_nombre(request))
    if not filtros.is_valid():
        raise ErrorApi(400, f'Filtros inválidos: {", ".join(filtros.errors)}.')
    lista, hay_mas = _lista(
        filtrar_proyectos(valores_de_filtros(filtros)),
        lambda p: {
            'id': p.pk,
            'nombre': p.nombre,
            'estado': p.get_estado_display(),
            'resumen': p.resumen,
            'etiquetas': [e.nombre for e in p.etiquetas.all()],
            'url': _url(request, p),
        },
    )
    return {'proyectos': lista, 'hay_mas': hay_mas}, f'{len(lista)} proyectos'


@herramienta(
    'proyecto',
    '/api/v1/proyectos/1/',
    'Un proyecto: descripción, objetivos, tareas, materiales y qué falta para armarlo.',
)
def proyecto(request, pk):
    from proyectos.models import Proyecto
    from proyectos.servicios import factibilidad

    p = _obtener(
        Proyecto.objects.prefetch_related(
            'etiquetas', 'objetivos', 'tareas', 'materiales__componente'
        ),
        pk,
        'el proyecto',
    )
    materiales = list(p.materiales.all())
    datos = {
        'id': p.pk,
        'nombre': p.nombre,
        'estado': p.get_estado_display(),
        'resumen': p.resumen,
        'descripcion': p.descripcion,
        'repositorio': p.repositorio,
        'etiquetas': [e.nombre for e in p.etiquetas.all()],
        'objetivos': [
            {'objetivo': o.texto, 'estado': o.get_estado_display()} for o in p.objetivos.all()
        ],
        'tareas': [{'tarea': t.titulo, 'estado': t.get_estado_display()} for t in p.tareas.all()],
        'materiales': [
            {
                'componente': m.componente.nombre,
                'componente_id': m.componente_id,
                'cantidad': m.cantidad,
                'rol': m.rol,
                'situacion': m.get_situacion_display(),
            }
            for m in materiales
        ],
        'faltan': [
            {
                'componente': f.componente.nombre,
                'componente_id': f.componente.pk,
                'necesita': f.necesita,
                'disponible': f.disponible,
                'falta': f.falta,
                'cubren_equivalentes': [
                    {'componente': e.nombre, 'cantidad': n} for e, n in f.cubierto
                ],
            }
            for f in factibilidad(materiales)
        ],
        'url': _url(request, p),
    }
    return datos, p.nombre


@herramienta(
    'bitacora',
    '/api/v1/proyectos/1/bitacora/',
    'Las entradas de la bitácora de un proyecto, la más reciente primero.',
)
def bitacora(request, pk):
    from proyectos.models import Proyecto

    p = _obtener(Proyecto.objects.all(), pk, 'el proyecto')
    lista, hay_mas = _lista(
        p.bitacora.prefetch_related('componentes').order_by('-fecha', '-pk'),
        lambda e: {
            'id': e.pk,
            'fecha': e.fecha.isoformat(),
            'tipo': e.get_tipo_display(),
            'titulo': str(e),
            'texto': e.texto,
            'sintoma': e.sintoma,
            'causa': e.causa,
            'solucion': e.solucion,
            'componentes': [c.nombre for c in e.componentes.all()],
            'url': _url(request, e),
        },
    )
    return {'proyecto': p.nombre, 'entradas': lista, 'hay_mas': hay_mas}, f'{len(lista)} entradas'


@herramienta(
    'ayuda',
    '/api/v1/ayuda/',
    'Los temas de la ayuda de Bodega: cómo funciona cada parte, y los que escribió el usuario '
    '(propio: true).',
)
def ayuda_temas(request):
    temas = [
        {'tema': t.slug, 'titulo': t.titulo, 'resumen': t.resumen, 'propio': t.propio}
        for t in ayuda.todos()
    ]
    return {'temas': temas}, f'{len(temas)} temas'


@herramienta(
    'ayuda_tema',
    '/api/v1/ayuda/inventario/',
    'Un tema de la ayuda, en Markdown, con las notas que el usuario le agregó (notas).',
)
def ayuda_tema(request, slug):
    tema = ayuda.tema(slug)
    if tema is None:
        raise ErrorApi(404, f'No existe el tema «{slug}».')
    datos = {
        'tema': tema.slug,
        'titulo': tema.titulo,
        'texto': tema.texto,
        'propio': tema.propio,
        'notas': '' if tema.propio else ayuda.notas(tema.slug),  # D-078
        'url': request.build_absolute_uri(tema.get_absolute_url()),
    }
    return datos, tema.titulo
