from django.contrib import messages
from django.db.models import Prefetch, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.html import format_html
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from archivos import views as archivos
from compras.models import LineaPedido
from core import filas
from core.csv_excel import respuesta_csv
from core.htmx import render_htmx
from core.listas import paginar, valores_de_filtros
from inventario import equivalentes as equivalencias
from inventario.filtros import FiltrosInventario, filtrar_componentes
from inventario.formularios import (
    SECCIONES,
    FormularioAjuste,
    FormularioComponente,
    FormularioEquivalente,
)
from inventario.models import AjusteInventario, Componente, Existencia, Ubicacion
from inventario.servicios import NoSePuedeAjustar
from inventario.servicios import ajustar as ajustar_existencia


@require_GET
def lista(request):
    """INV-6: qué hay y dónde está. Con HTMX, solo el fragmento de resultados."""
    filtros = FiltrosInventario(request.GET)
    pagina = paginar(request, filtrar_componentes(valores_de_filtros(filtros)))
    contexto = {
        'filtros': filtros,
        'pagina': pagina,
        'inventario_vacio': not Componente.objects.activos().exists(),
        'sustantivo': 'componente',
        'plantilla_resultados': 'inventario/parciales/resultados.html',
    }
    return render_htmx(request, 'inventario/lista.html', 'parciales/lista_htmx.html', contexto)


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
COMPRAS = LineaPedido.objects.select_related('pedido__tienda').order_by(
    '-pedido__fecha_compra', '-pk'
)


AJUSTES_EN_LA_FICHA = 10  # Los más recientes; todos están en el admin


@require_GET
def componente(request, pk):
    """Ficha del componente: qué es, cómo es, cuántos hay y dónde. También los desactivados."""
    existencias = Existencia.objects.select_related('ubicacion__padre__padre')
    componente = get_object_or_404(
        Componente.objects.con_cantidades()
        .select_related('categoria__padre__padre', 'por_comprar')
        .prefetch_related(
            'especificaciones',
            'enlaces',
            'etiquetas',
            'adjuntos',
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
    contexto = {
        'componente': componente,
        'ajustes': list(ajustes[: AJUSTES_EN_LA_FICHA + 1]),
        'ajustes_en_la_ficha': AJUSTES_EN_LA_FICHA,
        **archivos.contexto_adjuntos(
            componente.adjuntos.all(), reverse('inventario:agregar_adjunto', args=[pk])
        ),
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
    """
    componente = get_object_or_404(Componente, pk=pk) if pk else Componente()
    datos = request.POST if request.method == 'POST' else None
    formulario = FormularioComponente(datos, instance=componente)
    avisos = {}
    if not Ubicacion.objects.exists():
        avisos['existencias'] = format_html(
            'Todavía no hay ubicaciones. '
            '<a href="{}">Cree la primera en el admin</a> y vuelva aquí.',
            reverse('admin:inventario_ubicacion_add'),
        )
    secciones = filas.formsets_de(SECCIONES, componente, datos, avisos)

    if datos is not None and (guardado := filas.guardar(formulario, secciones)):
        messages.success(request, f'Se guardó «{guardado.nombre}».')
        if filas.seguir_editando(request):
            return redirect('inventario:editar', pk=guardado.pk)
        return redirect(guardado)

    contexto = {
        **filas.contexto(formulario, secciones, enviado=datos is not None),
        'componente': componente,
        'volver': componente.get_absolute_url() if componente.pk else reverse('inventario:lista'),
        'migas_nuevo': [('Inventario', reverse('inventario:lista'))],
    }
    return render(request, 'inventario/editar.html', contexto)


@require_http_methods(['GET', 'POST'])
def equivalentes(request, pk):
    """CAT-8, D-044: los equivalentes de un componente, para marcar uno nuevo o quitarlos."""
    componente = get_object_or_404(Componente, pk=pk)
    actuales = equivalencias.de(componente)
    formulario = FormularioEquivalente(
        request.POST or None, componente=componente, ya=[e.componente.pk for e in actuales]
    )
    if request.method == 'POST' and formulario.is_valid():
        otro = formulario.cleaned_data['equivalente']
        equivalencias.marcar(componente, otro, formulario.cleaned_data['nota'])
        messages.success(request, f'«{componente.nombre}» y «{otro.nombre}» son equivalentes.')
        return redirect('inventario:equivalentes', pk=pk)
    contexto = {
        'componente': componente,
        'equivalentes': actuales,
        'formulario': formulario,
        'migas': componente.migas(),
    }
    return render(request, 'inventario/equivalentes.html', contexto)


@require_POST
def quitar_equivalente(request, pk, equivalencia):
    """Deja de considerarlos equivalentes. Solo un par de este componente."""
    componente = get_object_or_404(Componente, pk=pk)
    if not equivalencias.quitar(componente, equivalencia):
        raise Http404
    messages.success(request, 'Se quitó el equivalente.')
    return redirect('inventario:equivalentes', pk=pk)


@require_http_methods(['GET', 'POST'])
def ajustar(request, pk, existencia):
    """INV-5: sumar o restar unidades de una existencia, con su motivo (D-037)."""
    existencia = get_object_or_404(
        Existencia.objects.select_related('componente', 'ubicacion__padre__padre'),
        pk=existencia,
        componente=pk,
    )
    componente = existencia.componente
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
            return redirect(f'{componente.get_absolute_url()}#titulo-existencias')
    contexto = {
        'formulario': formulario,
        'existencia': existencia,
        'componente': componente,
        'migas': componente.migas(),
    }
    return render(request, 'inventario/ajustar.html', contexto)
