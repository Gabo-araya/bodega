"""Pantallas de proyectos (PRY-1, PRY-2, PRY-7) y su bitácora (BIT-1…3, BIT-5, BIT-9).

La ficha va en pestañas, cada una su página.
"""

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Prefetch, Q
from django.http import FileResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from archivos import views as archivos
from archivos.models import foto_de_lista, fotos
from archivos.subidas import excedidos
from core import filas, pares
from core.csv_excel import numero_decimal, respuesta_csv
from core.htmx import render_htmx
from core.listas import paginar, valores_de_filtros
from inventario.models import ESTADOS_DISPONIBLES, AjusteInventario
from proyectos import articulo as blog
from proyectos import servicios
from proyectos.costos import costo
from proyectos.filtros import (
    FiltrosBitacora,
    FiltrosProyectos,
    filtrar_entradas,
    filtrar_proyectos,
)
from proyectos.formularios import (
    MATERIALES,
    OBJETIVOS,
    TAREAS,
    FormularioDuplicar,
    FormularioEntrada,
    FormularioEntradaRapida,
    FormularioInstalar,
    FormularioProyecto,
    FormularioPublicacion,
    FormularioSoloProyecto,
)
from proyectos.models import (
    EntradaBitacora,
    EstadoObjetivo,
    EstadoTarea,
    Material,
    Proyecto,
    Situacion,
)
from proyectos.servicios import (
    NoSePuedeInstalar,
    cuanto_falta,
    factibilidad,
    instalar,
    por_actividad,
)
from proyectos.servicios import lista_de_compras as lista_calculada

# PRY-7: (nombre, ruta). Las demás pestañas se suman a medida que existen.
PESTANAS = [
    ('Resumen', 'proyectos:proyecto'),
    ('Objetivos y tareas', 'proyectos:objetivos'),
    ('Materiales', 'proyectos:materiales'),
    ('Bitácora', 'proyectos:bitacora'),
    ('Galería', 'proyectos:galeria'),  # DOC-7, D-043
    ('Archivos', 'proyectos:archivos'),
    ('Artículo', 'proyectos:articulo'),
]

# Niveles de título del artículo en la vista previa: bajo el <h1> del proyecto y un <h2>.
NIVELES_VISTA_PREVIA = {'titulo': 3, 'seccion': 4, 'entrada': 5, 'texto': 6}


@require_GET
def lista(request):
    filtros = FiltrosProyectos(request.GET)
    # D-062: con la miniatura de su portada, o de su primera foto si no se eligió.
    proyectos = filtrar_proyectos(valores_de_filtros(filtros)).annotate(
        portada_lista_id=foto_de_lista('proyecto', 'portada_id')
    )
    pagina = paginar(request, proyectos)
    pagina.object_list = list(pagina.object_list)
    faltan = cuanto_falta([p.pk for p in pagina.object_list])  # FAC-2, en cada fila
    for p in pagina.object_list:
        p.faltan = faltan.get(p.pk)
    contexto = {
        'filtros': filtros,
        'pagina': pagina,
        'sin_proyectos': not Proyecto.objects.exists(),
        'sustantivo': 'proyecto',
        'plantilla_resultados': 'proyectos/parciales/resultados.html',
    }
    return render_htmx(request, 'proyectos/lista.html', 'parciales/lista_htmx.html', contexto)


def _ficha(request, pk, pestana, plantilla, consulta=None, parcial=None, **contexto):
    """Página de una pestaña: el proyecto, sus pestañas con la actual marcada y lo propio.

    `parcial`: el fragmento que se entrega cuando HTMX lo pide (por ejemplo, otra página de una
    lista dentro de la pestaña).
    """
    proyecto = get_object_or_404(
        # «is None»: un QuerySet en un «or» se evalúa entero para saber si está vacío.
        (Proyecto.objects if consulta is None else consulta)
        .select_related('portada')
        .prefetch_related('etiquetas'),
        pk=pk,
    )
    contexto = {
        'proyecto': proyecto,
        'pestanas': [(n, reverse(r, args=[pk]), n == pestana) for n, r in PESTANAS],
        'pestana': pestana,
        **{k: v(proyecto) if callable(v) else v for k, v in contexto.items()},
    }
    if parcial:
        return render_htmx(request, plantilla, parcial, contexto)
    return render(request, plantilla, contexto)


@require_GET
def proyecto(request, pk):
    """Pestaña Resumen: portada, descripción, repositorio, costo e historial de estados."""
    return _ficha(
        request,
        pk,
        'Resumen',
        'proyectos/proyecto.html',
        Proyecto.objects.prefetch_related('cambios_de_estado', 'materiales'),
        costo=lambda p: costo(p.materiales.all()),  # PRY-6: aquí, solo el total
        # D-062: sin portada elegida, la primera de sus fotos.
        portada=lambda p: p.portada or fotos(p.adjuntos.all()).first(),
        relacionados=lambda p: servicios.relacionados.de(p, Proyecto.objects.all()),  # PRY-9
    )


# PRY-9, D-045: lo que dice la página de proyectos relacionados (core/pares.html).
TEXTOS_RELACIONADOS = {
    'titulo': 'Relacionados',
    'explicacion': (
        'Proyectos que tienen que ver con este: una versión anterior o siguiente, uno que usa '
        'un módulo suyo. Se ven en ambos proyectos.'
    ),
    'sin_pares': 'Todavía no tiene proyectos relacionados.',
    'etiqueta': 'Proyecto relacionado',
    'elegir': 'Elija un proyecto',
    'ayuda_nota': 'Opcional. Ej.: versión 2; usa su módulo de riego.',
    'boton': 'Relacionar',
    'marcado': '«{uno.nombre}» y «{otro.nombre}» quedaron relacionados.',
    'ancla': 'titulo-relacionados',
}


@require_http_methods(['GET', 'POST'])
def relacionados(request, pk):
    return pares.editar(
        request,
        get_object_or_404(Proyecto, pk=pk),
        servicios.relacionados,
        consulta=Proyecto.objects.all(),
        opciones=Proyecto.objects.all(),
        textos=TEXTOS_RELACIONADOS,
        plantilla_item='proyectos/parciales/relacionado.html',
        url_quitar='proyectos:quitar_relacionado',
    )


@require_POST
def quitar_relacionado(request, pk, relacion):
    return pares.quitar(
        request,
        get_object_or_404(Proyecto, pk=pk),
        servicios.relacionados,
        relacion,
        reverse('proyectos:relacionados', args=[pk]),
    )


@require_http_methods(['GET', 'POST'])
def duplicar(request, pk):
    """PRY-10, D-045: un proyecto nuevo a partir de este (servicios.duplicar)."""
    original = get_object_or_404(Proyecto, pk=pk)
    formulario = FormularioDuplicar(
        request.POST or None, initial={'nombre': f'{original.nombre} (copia)'[:120]}
    )
    if request.method == 'POST' and formulario.is_valid():
        copia = servicios.duplicar(original, formulario.cleaned_data['nombre'])
        messages.success(request, f'Se creó «{copia.nombre}» a partir de «{original.nombre}».')
        return redirect(copia)
    contexto = {'proyecto': original, 'formulario': formulario, 'migas': original.migas()}
    return render(request, 'proyectos/duplicar.html', contexto)


@require_GET
def objetivos(request, pk):
    """Pestaña Objetivos y tareas: cada objetivo con sus tareas; al final, las sueltas."""
    return _ficha(
        request,
        pk,
        'Objetivos y tareas',
        'proyectos/objetivos.html',
        # BIT-4: con las entradas que citan cada objetivo y tarea.
        Proyecto.objects.prefetch_related('objetivos__citado_en', 'tareas__citada_en'),
        plan=_plan,
    )


def _plan(proyecto):
    """Objetivos con sus tareas, tareas sin objetivo y el avance (lo descartado no cuenta)."""
    objetivos, tareas = list(proyecto.objetivos.all()), list(proyecto.tareas.all())
    por_objetivo = {o.pk: [] for o in objetivos}
    sueltas = []
    for t in tareas:
        por_objetivo.get(t.objetivo_id, sueltas).append(t)
    vigentes_o = [o for o in objetivos if o.estado != EstadoObjetivo.DESCARTADO]
    vigentes_t = [t for t in tareas if t.estado != EstadoTarea.DESCARTADA]
    return {
        'objetivos': [(o, por_objetivo[o.pk]) for o in objetivos],
        'sueltas': sueltas,
        'cumplidos': sum(o.estado == EstadoObjetivo.CUMPLIDO for o in vigentes_o),
        'objetivos_vigentes': len(vigentes_o),
        'hechas': sum(t.estado == EstadoTarea.HECHA for t in vigentes_t),
        'tareas_vigentes': len(vigentes_t),
    }


@require_http_methods(['GET', 'POST'])
def editar_objetivos(request, pk):
    """Objetivos y tareas en un solo formulario con filas; todo o nada (core/filas.py)."""
    proyecto = get_object_or_404(Proyecto, pk=pk)
    datos = request.POST if request.method == 'POST' else None
    formulario = FormularioSoloProyecto(datos, instance=proyecto)
    secciones = filas.formsets_de([OBJETIVOS, TAREAS], proyecto, datos)
    # Se guardan primero las tareas: si en el mismo envío se quita un objetivo, sus tareas ya
    # están guardadas y el borrado las deja sin objetivo (SET_NULL), en vez de apuntar a nada.
    if datos is not None and filas.guardar(formulario, secciones[::-1]):
        messages.success(request, 'Se guardaron los objetivos y las tareas.')
        if filas.seguir_editando(request):
            return redirect('proyectos:editar_objetivos', pk=pk)
        return redirect('proyectos:objetivos', pk=pk)

    volver = reverse('proyectos:objetivos', args=[pk])
    contexto = {
        **filas.contexto(formulario, secciones, enviado=datos is not None),
        'proyecto': proyecto,
        'migas': [*proyecto.migas(), ('Objetivos y tareas', volver)],
        'volver': volver,
        'titulo': 'Objetivos y tareas',
    }
    return render(request, 'proyectos/editar_filas.html', contexto)


@require_GET
def materiales(request, pk):
    """Pestaña Materiales: la lista, su situación y si se puede armar con lo disponible."""
    ajustes = AjusteInventario.objects.select_related('ubicacion__padre__padre')
    return _ficha(
        request,
        pk,
        'Materiales',
        'proyectos/materiales.html',
        Proyecto.objects.prefetch_related(
            Prefetch(
                'materiales',
                queryset=Material.objects.select_related('componente').prefetch_related(
                    Prefetch('ajustes', queryset=ajustes)
                ),
            )
        ),
        faltantes=lambda p: factibilidad(p.materiales.all()),
        costo=lambda p: costo(p.materiales.all()),  # PRY-6
    )


@require_http_methods(['GET', 'POST'])
def editar_materiales(request, pk):
    """Materiales no instalados, en un formulario con filas; todo o nada (core/filas.py)."""
    proyecto = get_object_or_404(Proyecto, pk=pk)
    datos = request.POST if request.method == 'POST' else None
    formulario = FormularioSoloProyecto(datos, instance=proyecto)
    secciones = filas.formsets_de([MATERIALES], proyecto, datos)
    if datos is not None and filas.guardar(formulario, secciones):
        messages.success(request, 'Se guardaron los materiales.')
        if filas.seguir_editando(request):
            return redirect('proyectos:editar_materiales', pk=pk)
        return redirect('proyectos:materiales', pk=pk)

    volver = reverse('proyectos:materiales', args=[pk])
    contexto = {
        **filas.contexto(formulario, secciones, enviado=datos is not None),
        'proyecto': proyecto,
        'migas': [*proyecto.migas(), ('Materiales', volver)],
        'volver': volver,
        'titulo': 'Materiales',
    }
    return render(request, 'proyectos/editar_filas.html', contexto)


@require_http_methods(['GET', 'POST'])
def instalar_material(request, pk, material_pk):
    """D-022: elegir de dónde salen las piezas; se descuentan con un ajuste."""
    material = get_object_or_404(
        Material.objects.select_related('proyecto', 'componente'), pk=material_pk, proyecto=pk
    )
    volver = reverse('proyectos:materiales', args=[pk])
    if material.situacion == Situacion.INSTALADO:
        messages.info(request, f'«{material.componente}» ya estaba instalado.')
        return redirect(volver)
    existencias = material.componente.existencias.filter(
        estado__in=ESTADOS_DISPONIBLES
    ).select_related('ubicacion__padre__padre')
    datos = request.POST if request.method == 'POST' else None
    formulario = FormularioInstalar(datos, material=material, existencias=existencias)
    if datos is not None and formulario.is_valid():
        try:
            instalar(material.pk, formulario.cleaned_data['existencia'])
        except NoSePuedeInstalar as error:
            formulario.add_error('existencia', str(error))
        else:
            messages.success(
                request,
                f'Se instaló {material.cantidad} × «{material.componente}»: salió del inventario.',
            )
            return redirect(volver)
    contexto = {
        'material': material,
        'proyecto': material.proyecto,
        'formulario': formulario,
        'migas': [*material.proyecto.migas(), ('Materiales', volver)],
        'volver': volver,
    }
    return render(request, 'proyectos/instalar.html', contexto)


# --- Bitácora (BIT-1…3, BIT-5, BIT-9) ---

ENTRADAS_POR_PAGINA = 10  # Cada entrada muestra su texto completo


@require_http_methods(['GET', 'POST'])
def bitacora(request, pk):
    """Pestaña Bitácora: arriba la entrada rápida (BIT-9), abajo las entradas, la más nueva
    primero. Con HTMX, la paginación pide solo la lista."""
    formulario = FormularioEntradaRapida()
    if request.method == 'POST':
        formulario = FormularioEntradaRapida(
            request.POST,
            request.FILES,
            instance=EntradaBitacora(proyecto=get_object_or_404(Proyecto, pk=pk)),
            excedidos=excedidos(request),
        )
        if formulario.is_valid():
            try:
                entrada = formulario.save()
            except ValidationError as error:
                formulario.add_error(None, error)
            else:
                messages.success(request, f'Se anotó «{entrada}».')
                return redirect('proyectos:bitacora', pk=pk)

    return _ficha(
        request,
        pk,
        'Bitácora',
        'proyectos/bitacora.html',
        parcial='proyectos/parciales/entradas.html',
        formulario=formulario,
        pagina=paginar(
            request,
            EntradaBitacora.objects.filter(proyecto=pk).prefetch_related('adjuntos'),
            ENTRADAS_POR_PAGINA,
        ),
    )


@require_GET
def todas_las_bitacoras(request):
    """BIT-8 (D-028): las entradas de todos los proyectos, para buscar, por ejemplo, todos los
    errores. Misma mecánica que las demás listas: filtros en la URL y HTMX."""
    filtros = FiltrosBitacora(request.GET)
    contexto = {
        'filtros': filtros,
        'pagina': paginar(request, filtrar_entradas(valores_de_filtros(filtros))),
        'sin_entradas': not EntradaBitacora.objects.exists(),
        'sustantivo': 'entrada',
        'plantilla_resultados': 'proyectos/parciales/resultados_bitacora.html',
    }
    return render_htmx(
        request, 'proyectos/todas_las_bitacoras.html', 'parciales/lista_htmx.html', contexto
    )


@require_GET
def elegir_bitacora(request):
    """D-086: anotar desde cualquier página. Se elige el proyecto y se llega a su entrada rápida,
    la misma de su pestaña."""
    proyectos = por_actividad(Proyecto.objects.all())
    return render(request, 'proyectos/elegir_bitacora.html', {'proyectos': proyectos})


def _entrada(pk, entrada_pk, consulta=EntradaBitacora.objects):
    return get_object_or_404(consulta.select_related('proyecto'), pk=entrada_pk, proyecto=pk)


@require_GET
def entrada(request, pk, entrada_pk):
    """Una entrada con sus fotos y archivos, y lo que cita (BIT-4)."""
    e = _entrada(
        pk,
        entrada_pk,
        EntradaBitacora.objects.prefetch_related('adjuntos', 'componentes', 'objetivos', 'tareas'),
    )
    contexto = {
        'entrada': e,
        'migas': e.migas()[:-1],
        'adjuntos': archivos.contexto_adjuntos(
            e.adjuntos.all(), reverse('proyectos:agregar_adjunto_entrada', args=[pk, e.pk])
        ),
    }
    return render(request, 'proyectos/entrada.html', contexto)


@require_http_methods(['GET', 'POST'])
def editar_entrada(request, pk, entrada_pk=None):
    """Entrada completa: nueva (sin entrada_pk) o corregir una."""
    if entrada_pk:
        e = _entrada(pk, entrada_pk)
    else:
        e = EntradaBitacora(proyecto=get_object_or_404(Proyecto, pk=pk))
    datos = request.POST if request.method == 'POST' else None
    formulario = FormularioEntrada(datos, instance=e)
    if datos is not None and formulario.is_valid():
        guardada = formulario.save()
        messages.success(request, f'Se guardó «{guardada}».')
        return redirect(guardada)

    bitacora = reverse('proyectos:bitacora', args=[pk])
    contexto = {
        'formulario': formulario,
        'entrada': e,
        'titulo': 'Editar entrada' if e.pk else 'Nueva entrada',
        'migas': e.migas() if e.pk else [*e.proyecto.migas(), ('Bitácora', bitacora)],
        'volver': e.get_absolute_url() if e.pk else bitacora,
    }
    return render(request, 'proyectos/editar_entrada.html', contexto)


@require_http_methods(['GET', 'POST'])
def quitar_entrada(request, pk, entrada_pk):
    """GET pide confirmación; POST borra la entrada con sus fotos y archivos."""
    e = _entrada(pk, entrada_pk, EntradaBitacora.objects.prefetch_related('adjuntos'))
    if request.method == 'POST':
        nombre = str(e)
        # Los archivos del disco se borran al confirmar (archivos.models.borrar_archivos).
        with transaction.atomic():
            for adjunto in e.adjuntos.all():
                adjunto.delete()
            e.delete()
        messages.success(request, f'Se quitó la entrada «{nombre}».')
        return redirect('proyectos:bitacora', pk=pk)
    contexto = {'entrada': e, 'migas': e.migas(), 'volver': e.get_absolute_url()}
    return render(request, 'proyectos/quitar_entrada.html', contexto)


@require_http_methods(['GET', 'POST'])
def agregar_adjunto_entrada(request, pk, entrada_pk):
    return archivos.subir(request, entrada=_entrada(pk, entrada_pk))


@require_http_methods(['GET', 'POST'])
def articulo(request, pk):
    """Pestaña Artículo (BLG-4): la vista previa del borrador para el blog y qué queda fuera.
    Con POST, anota dónde y cuándo se publicó (BLG-5, D-047)."""
    publicacion = None
    if request.method == 'POST':
        proyecto = get_object_or_404(Proyecto, pk=pk)
        publicacion = FormularioPublicacion(request.POST, instance=proyecto)
        if publicacion.is_valid():
            publicacion.save()
            messages.success(
                request,
                'Se anotó dónde se publicó.'
                if proyecto.url_publicacion
                else 'Se quitó la publicación.',
            )
            return redirect(f'{reverse("proyectos:articulo", args=[pk])}#titulo-publicacion')
    return _ficha(
        request,
        pk,
        'Artículo',
        'proyectos/articulo.html',
        blog.consulta(),
        articulo=blog.armar,
        niveles=NIVELES_VISTA_PREVIA,
        publicacion=publicacion or (lambda p: FormularioPublicacion(instance=p)),
    )


@require_GET
def exportar_articulo(request, pk):
    """BLG-1, BLG-3: el .zip con el artículo en Markdown y HTML, y sus fotos (D-030)."""
    proyecto = get_object_or_404(blog.consulta(), pk=pk)
    if blog.armar(proyecto).vacio:
        messages.info(request, 'Todavía no hay qué publicar en este proyecto.')
        return redirect('proyectos:articulo', pk=pk)
    respuesta = FileResponse(
        blog.exportar(proyecto),
        as_attachment=True,
        filename=blog.nombre_zip(proyecto),
        content_type='application/zip',
    )
    respuesta['Cache-Control'] = 'no-store'
    return respuesta


@require_GET
def archivos_proyecto(request, pk):
    """Pestaña Archivos: fotos, diagramas, código y manuales del proyecto."""
    return _ficha(
        request,
        pk,
        'Archivos',
        'proyectos/archivos.html',
        Proyecto.objects.prefetch_related('adjuntos'),
        adjuntos=lambda p: {
            **archivos.contexto_adjuntos(
                p.adjuntos.all(), reverse('proyectos:agregar_adjunto', args=[p.pk])
            ),
            'estrella': {'principal': p.portada_id},  # D-067: la portada
        },
    )


@require_GET
def galeria(request, pk):
    """Pestaña Galería (DOC-7, D-043): las fotos del proyecto y de las entradas de su bitácora."""
    return _ficha(
        request,
        pk,
        'Galería',
        'proyectos/galeria.html',
        imagenes=lambda p: list(archivos.galeria(Q(proyecto=p) | Q(entrada__proyecto=p))),
    )


@require_http_methods(['GET', 'POST'])
def agregar_adjunto(request, pk):
    return archivos.subir(request, proyecto=get_object_or_404(Proyecto, pk=pk))


@require_http_methods(['GET', 'POST'])
def editar(request, pk=None):
    """Crear (sin pk) o editar los datos de un proyecto."""
    proyecto = (
        get_object_or_404(Proyecto.objects.prefetch_related('etiquetas'), pk=pk)
        if pk
        else Proyecto()
    )
    datos = request.POST if request.method == 'POST' else None
    formulario = FormularioProyecto(datos, instance=proyecto)
    if datos is not None and formulario.is_valid():
        guardado = formulario.save()
        messages.success(request, f'Se guardó el proyecto «{guardado}».')
        return redirect(guardado)

    contexto = {
        'formulario': formulario,
        'proyecto': proyecto,
        'migas': proyecto.migas() if proyecto.pk else [('Proyectos', reverse('proyectos:lista'))],
        'actual': 'Editar' if proyecto.pk else 'Nuevo proyecto',
        'volver': proyecto.get_absolute_url() if proyecto.pk else reverse('proyectos:lista'),
    }
    return render(request, 'proyectos/editar.html', contexto)


# --- Lista de compras calculada (FAC-6, D-026), dentro de "Por comprar" ---


@require_GET
def lista_de_compras(request):
    return render(request, 'proyectos/lista_de_compras.html', {'filas': lista_calculada()})


@require_GET
def lista_de_compras_csv(request):
    """D-024: la misma lista, para abrir en Excel."""
    encabezados = [
        'Componente', 'Modelo', 'Comprar', 'Para proyectos', 'Proyectos', 'Mínimo',
        'Anotado', 'Nota', 'Disponible hoy', 'Última tienda', 'Último precio', 'Moneda',
        'Enlace',
    ]  # fmt: skip
    filas_csv = []
    for f in lista_calculada():
        c, ultima = f.componente, f.ultima_compra
        anotacion = getattr(c, 'por_comprar', None)
        filas_csv.append([
            c.nombre,
            c.modelo,
            f.comprar,
            f.para_proyectos,
            ', '.join(f'{p.nombre} ({n})' for p, n in f.proyectos),
            c.cantidad_minima if c.cantidad_minima is not None else '',
            f.anotado,
            anotacion.nota if anotacion else '',
            c.disponible,
            ultima.pedido.tienda.nombre if ultima else '',
            numero_decimal(ultima.precio_unitario) if ultima else '',
            ultima.pedido.moneda if ultima else '',
            ultima.url_producto if ultima else '',
        ])  # fmt: skip
    return respuesta_csv('lista-de-compras', encabezados, filas_csv)
