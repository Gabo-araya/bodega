from django.contrib import messages
from django.db import transaction
from django.db.models import Prefetch, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.html import format_html
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from archivos import views as archivos
from archivos.models import foto_de_lista
from compras.costos import con_subtotal_del_pedido
from compras.models import LineaPedido
from core import filas, pares
from core.catalogos import destino_local
from core.csv_excel import respuesta_csv
from core.htmx import render_htmx
from core.listas import paginar, valores_de_filtros
from inventario import clonar
from inventario import documentos as documentos_compartidos
from inventario import equivalentes as equivalencias
from inventario.filtros import (
    FiltrosInventario,
    FiltrosUbicaciones,
    filtrar_componentes,
    filtrar_ubicaciones,
)
from inventario.formularios import (
    SECCIONES,
    FormularioAjuste,
    FormularioComponente,
    FormularioDocumento,
)
from inventario.models import AjusteInventario, Componente, Existencia, Ubicacion
from inventario.servicios import NoSePuedeAjustar
from inventario.servicios import ajustar as ajustar_existencia


def _encabezado_de_ubicacion(pk):
    """R1 (iteración 13): la ubicación filtrada, para verla arriba de lo que tiene: su foto
    principal (`foto_lista_id`), sus padres (`ancestros()`) y las de adentro (`hijas`)."""
    from archivos.models import foto_de_lista  # archivos depende de inventario, no al revés

    return (
        Ubicacion.objects.select_related('padre__padre__padre')
        .prefetch_related('hijas')
        .annotate(foto_lista_id=foto_de_lista('ubicacion', 'foto_id'))
        .filter(pk=pk)
        .first()
    )


def _ubicacion_inicial(request):
    """La ubicación de `?ubicacion=<pk>` (en GET o en la URL del POST), o None."""
    valor = request.GET.get('ubicacion', '')
    return Ubicacion.objects.filter(pk=valor).first() if valor.isdigit() else None


@require_GET
def lista(request):
    """INV-6: qué hay y dónde está. Con HTMX, solo el fragmento de resultados."""
    filtros = FiltrosInventario(request.GET)
    # D-057: con la miniatura de cada uno (solo en la lista; el CSV no la necesita).
    # Sus especificaciones, en cada fila (pedido del usuario en la iteración 13).
    componentes = filtrar_componentes(valores_de_filtros(filtros)).con_foto()
    pagina = paginar(request, componentes.prefetch_related('especificaciones'))
    por_ubicacion = filtros.cleaned_data['ubicacion'] if filtros.is_valid() else None
    contexto = {
        'filtros': filtros,
        'pagina': pagina,
        'ubicacion': _encabezado_de_ubicacion(por_ubicacion) if por_ubicacion else None,
        'inventario_vacio': not Componente.objects.activos().exists(),
        # D-070: el id de la ubicación filtrada, o None.
        'por_ubicacion': por_ubicacion,
        'plantilla_oob': 'inventario/parciales/boton_nuevo.html',
        'sustantivo': 'componente',
        'plantilla_resultados': 'inventario/parciales/resultados.html',
    }
    return render_htmx(request, 'inventario/lista.html', 'parciales/lista_htmx.html', contexto)


@require_GET
def ubicaciones(request):
    """Pestaña Ubicaciones (D-063): como la de componentes, con filtros y su primera foto."""
    filtros = FiltrosUbicaciones(request.GET)
    contexto = {
        'filtros': filtros,
        'pagina': paginar(request, filtrar_ubicaciones(valores_de_filtros(filtros))),
        'sin_ubicaciones': not Ubicacion.objects.exists(),
        'sustantivo': 'ubicación',
        'plural': 'ubicaciones',
        'plantilla_resultados': 'inventario/parciales/resultados_ubicaciones.html',
    }
    return render_htmx(
        request, 'inventario/ubicaciones.html', 'parciales/lista_htmx.html', contexto
    )


@require_GET
def lista_csv(request):
    """INV-8: los componentes de la lista, con sus filtros y sin paginar, en CSV para Excel.
    Una fila por componente; sus ubicaciones, juntas en una columna (D-033)."""
    filas = [
        [
            c.nombre,
            c.modelo,
            c.fabricante,
            c.categoria.ruta,
            c.resumen,
            ', '.join(e.nombre for e in c.etiquetas.all()),
            c.disponible,
            c.asignado,
            c.total,
            c.cantidad_minima if c.cantidad_minima is not None else '',
            '; '.join(e.donde for e in c.existencias.all()),
            request.build_absolute_uri(c.get_absolute_url()),
        ]
        for c in filtrar_componentes(valores_de_filtros(FiltrosInventario(request.GET)))
    ]
    encabezados = [
        'Componente', 'Modelo', 'Fabricante', 'Categoría', 'Resumen', 'Etiquetas', 'Disponible',
        'Reservado', 'Total', 'Mínimo', 'Ubicaciones', 'Ficha',
    ]  # fmt: skip
    return respuesta_csv('inventario', encabezados, filas)


# COM-5: las compras de un componente, la más reciente primero, con su pedido y tienda.
# COM-8: con el subtotal de su pedido, para el costo unitario efectivo.
COMPRAS = (
    con_subtotal_del_pedido(LineaPedido.objects)
    .select_related('pedido__tienda')
    .order_by('-pedido__fecha_compra', '-pk')
)


AJUSTES_EN_LA_FICHA = 10  # Los más recientes; todos están en el admin


@require_GET
def componente(request, pk):
    """Ficha del componente: qué es, cómo es, cuántos hay y dónde. También los desactivados."""
    # D-060: con la primera foto de cada ubicación, para encontrarla en el taller.
    existencias = Existencia.objects.select_related('ubicacion__padre__padre').annotate(
        foto_ubicacion_id=foto_de_lista('ubicacion', 'ubicacion__foto_id', 'ubicacion')
    )
    componente = get_object_or_404(
        Componente.objects.con_cantidades()
        .con_foto()  # D-057: cuál de sus fotos se ve en la lista
        .select_related('categoria__padre__padre', 'por_comprar')
        .prefetch_related(
            'especificaciones',
            'enlaces',
            'etiquetas',
            Prefetch('existencias', queryset=existencias),
            Prefetch('compras', queryset=COMPRAS),
            'materiales__proyecto',  # FAC-5: en qué proyectos se usa
            'citado_en__proyecto',  # BIT-4: qué entradas de bitácora lo citan
        ),
        pk=pk,
    )
    ajustes = (
        AjusteInventario.objects.filter(componente=componente)
        .select_related('ubicacion__padre__padre', 'material__proyecto')
        .order_by('-creado', '-pk')
    )
    # DOC-8, D-046; D-065: también fotos de otros y las de sus ubicaciones.
    propios, compartidos, de_ubicaciones = documentos_compartidos.de(componente)
    contexto = {
        'componente': componente,
        'ajustes': list(ajustes[: AJUSTES_EN_LA_FICHA + 1]),
        'ajustes_en_la_ficha': AJUSTES_EN_LA_FICHA,
        **archivos.contexto_adjuntos(
            propios,
            reverse('inventario:agregar_adjunto', args=[pk]),
            [a for a in compartidos if not a.es_imagen],
            reverse('inventario:documentos', args=[pk]),
        ),
        # D-065: las fotos de otros componentes que usa y las de las ubicaciones donde está.
        'fotos_compartidas': [a for a in compartidos if a.es_imagen],
        'fotos_ubicaciones': de_ubicaciones,
        'representativa': componente.foto_lista_id,  # D-057
        # D-067: la estrella, también en las fotos de otros y de sus ubicaciones.
        'estrella': {'principal': componente.foto_id, 'componente': componente.pk},
        'equivalentes': equivalencias.de(componente),  # CAT-8, D-044
        # DOC-7, D-043: las fotos de las entradas de bitácora que lo citan (BIT-4).
        'fotos_citadas': list(archivos.galeria(Q(entrada__componentes=componente))),
    }
    return render(request, 'inventario/componente.html', contexto)


@require_http_methods(['GET', 'POST'])
def agregar_adjunto(request, pk):
    return archivos.subir(request, componente=get_object_or_404(Componente, pk=pk))


@require_http_methods(['GET', 'POST'])
def editar_componente(request, pk=None):
    """D-016: crear (sin pk) o editar un componente con sus filas, todo en una página.

    Todo o nada: si el componente o alguna fila tiene un error, no se guarda nada (core/filas.py).
    Con `?desde=<pk>`, el componente nuevo parte como copia de otro (D-051, inventario/clonar.py).
    """
    componente = get_object_or_404(Componente, pk=pk) if pk else Componente()
    original = _original(request) if pk is None else None
    datos = request.POST if request.method == 'POST' else None
    ficha, iniciales = clonar.iniciales(original) if original and datos is None else ({}, {})
    formulario = FormularioComponente(datos, instance=componente, initial=ficha)
    documentos = (
        clonar.FormularioDocumentosDelOriginal(datos, original=original) if original else None
    )
    if documentos is not None and not documentos.fields['documentos'].queryset.exists():
        documentos = None  # El original no tiene documentos: no hay nada que ofrecer
    avisos = {}
    if not Ubicacion.objects.exists():
        avisos['existencias'] = format_html(
            'Todavía no hay ubicaciones. <a href="{}">Cree la primera en Config</a> y vuelva aquí.',
            reverse('config:ubicacion_nueva'),
        )
    ubicacion = _ubicacion_inicial(request) if pk is None and original is None else None
    if ubicacion and datos is None:
        # Desde el inventario filtrado por una ubicación: «Dónde está» parte con ella elegida.
        # Si no se escribe la cantidad, la fila no cambió y no se guarda (core/filas.py).
        iniciales['existencias'] = [{'ubicacion': ubicacion.pk}]
    secciones = filas.formsets_de(SECCIONES, componente, datos, avisos, iniciales)

    if datos is not None and (documentos is None or documentos.is_valid()):
        with transaction.atomic():
            guardado = filas.guardar(formulario, secciones)
            if guardado and documentos is not None:
                guardado.documentos_compartidos.add(*documentos.cleaned_data['documentos'])
        if guardado:
            messages.success(request, f'Se guardó «{guardado.nombre}».')
            if filas.seguir_editando(request):
                return redirect('inventario:editar', pk=guardado.pk)
            return redirect(guardado)

    contexto = {
        **filas.contexto(formulario, secciones, enviado=datos is not None),
        'componente': componente,
        'original': original,
        'documentos': documentos,
        'volver': (original or componente).get_absolute_url()
        if (original or componente.pk)
        else reverse('inventario:lista') + (f'?ubicacion={ubicacion.pk}' if ubicacion else ''),
        'migas_nuevo': [('Inventario', reverse('inventario:lista'))],
    }
    return render(request, 'inventario/editar.html', contexto)


def _original(request):
    """El componente que se clona (`?desde=<pk>`), o None. Uno que no existe es un 404."""
    desde = request.GET.get('desde')
    if not desde:
        return None
    if not desde.isdigit():
        raise Http404
    return get_object_or_404(
        Componente.objects.prefetch_related('etiquetas', 'especificaciones', 'enlaces'),
        pk=desde,
    )


# CAT-8, D-044: lo que dice la página de equivalentes (core/pares.html).
TEXTOS_EQUIVALENTES = {
    'titulo': 'Equivalentes',
    'explicacion': (
        'Componentes que lo pueden reemplazar, y él a ellos. Solo cuentan los que se marcan '
        'aquí: si A equivale a B y B a C, A no equivale a C.'
    ),
    'sin_pares': 'Todavía no tiene equivalentes.',
    'etiqueta': 'Componente equivalente',
    'elegir': 'Elija un componente',
    'ayuda_nota': 'Opcional. Ej.: mismo pinout; solo a 3,3 V.',
    'boton': 'Marcar como equivalente',
    'marcado': '«{uno.nombre}» y «{otro.nombre}» son equivalentes.',
    'ancla': 'titulo-equivalentes',
}


@require_http_methods(['GET', 'POST'])
def equivalentes(request, pk):
    """CAT-8, D-044: marcar un equivalente o quitarlo. Solo se ofrecen los activos."""
    return pares.editar(
        request,
        get_object_or_404(Componente, pk=pk),
        equivalencias.pares,
        consulta=Componente.objects.con_cantidades().order_by('nombre'),
        opciones=Componente.objects.filter(activo=True).order_by('nombre'),
        textos=TEXTOS_EQUIVALENTES,
        plantilla_item='inventario/parciales/equivalente.html',
        url_quitar='inventario:quitar_equivalente',
    )


@require_POST
def quitar_equivalente(request, pk, equivalencia):
    return pares.quitar(
        request,
        get_object_or_404(Componente, pk=pk),
        equivalencias.pares,
        equivalencia,
        reverse('inventario:equivalentes', args=[pk]),
    )


@require_http_methods(['GET', 'POST'])
def documentos(request, pk):
    """DOC-8, D-046: usar un documento (o una foto, D-065) de otro componente, o dejarlo."""
    componente = get_object_or_404(Componente, pk=pk)
    formulario = FormularioDocumento(
        request.POST or None, opciones=documentos_compartidos.disponibles(componente)
    )
    if request.method == 'POST' and formulario.is_valid():
        documento = formulario.cleaned_data['documento']
        componente.documentos_compartidos.add(documento)
        de = documento.componente.nombre
        messages.success(
            request, f'«{componente.nombre}» usa ahora «{documento.titulo}», de «{de}».'
        )
        return redirect(request.path)
    contexto = {
        'componente': componente,
        'compartidos': componente.documentos_compartidos.select_related('componente'),
        'formulario': formulario,
        'migas': componente.migas(),
    }
    return render(request, 'inventario/documentos.html', contexto)


@require_POST
def soltar_documento(request, pk, adjunto):
    """Deja de usar un documento de otro componente; el documento sigue en su dueño."""
    componente = get_object_or_404(Componente, pk=pk)
    documento = get_object_or_404(
        componente.documentos_compartidos.select_related('componente'), pk=adjunto
    )
    componente.documentos_compartidos.remove(documento)
    if componente.foto_id == documento.pk:  # D-065: era la que se ve en la lista
        componente.foto = None
        componente.save(update_fields=['foto'])
    messages.success(
        request,
        f'«{componente.nombre}» ya no usa «{documento.titulo}»; '
        f'sigue en «{documento.componente.nombre}».',
    )
    return redirect('inventario:documentos', pk)


@require_http_methods(['GET', 'POST'])
def ajustar(request, pk, existencia):
    """INV-5: sumar o restar unidades de una existencia, con su motivo (D-037). Con `?volver=`
    (desde la lista del inventario, R3, D-082), ajustar y cancelar vuelven ahí, con sus filtros."""
    existencia = get_object_or_404(
        Existencia.objects.select_related('componente', 'ubicacion__padre__padre'),
        pk=existencia,
        componente=pk,
    )
    componente = existencia.componente
    volver = destino_local(request) or f'{componente.get_absolute_url()}#titulo-existencias'
    formulario = FormularioAjuste(request.POST or None)
    if request.method == 'POST' and formulario.is_valid():
        try:
            ajuste = ajustar_existencia(
                existencia.pk,
                formulario.diferencia,
                formulario.cleaned_data['motivo'],
                formulario.cleaned_data['nota'],
            )
        except NoSePuedeAjustar as error:
            formulario.add_error(None, str(error))
        else:
            messages.success(
                request,
                f'{componente.nombre}: {ajuste.diferencia:+} en {existencia.ubicacion.ruta} '
                f'({ajuste.get_motivo_display().lower()}).',
            )
            return redirect(volver)
    contexto = {
        'formulario': formulario,
        'volver': volver,
        'existencia': existencia,
        'componente': componente,
        'migas': componente.migas(),
    }
    return render(request, 'inventario/ajustar.html', contexto)
