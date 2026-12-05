"""Pantallas de pedidos (COM-2, COM-3, COM-9)."""

from django.contrib import messages
from django.db import transaction
from django.db.models import Prefetch
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_http_methods

from archivos import views as archivos
from compras.filtros import FiltrosPedidos, filtrar_pedidos
from compras.formularios import (
    LINEAS,
    FormularioPedido,
    FormularioPorComprar,
    FormularioRecepcion,
    filas_de_recepcion,
)
from compras.models import LineaPedido, Pedido, PorComprar
from compras.servicios import NoSePuedeRecibir, Recepcion, recibir
from core import filas
from core.htmx import render_htmx
from core.listas import paginar, valores_de_filtros
from inventario.models import Componente, Ubicacion

LINEAS_CON_COMPONENTE = 'lineas__componente'


@require_GET
def lista(request):
    """Pedidos, los más recientes primero. Con HTMX, solo el fragmento de resultados."""
    filtros = FiltrosPedidos(request.GET)
    contexto = {
        'filtros': filtros,
        'pagina': paginar(request, filtrar_pedidos(valores_de_filtros(filtros))),
        'sin_pedidos': not Pedido.objects.exists(),
        'sustantivo': 'pedido',
        'plantilla_resultados': 'compras/parciales/resultados.html',
    }
    return render_htmx(request, 'compras/lista.html', 'parciales/lista_htmx.html', contexto)


@require_GET
def pedido(request, pk):
    pedido = get_object_or_404(
        Pedido.objects.select_related('tienda').prefetch_related(
            LINEAS_CON_COMPONENTE, 'lineas__ubicacion_recibida__padre__padre', 'adjuntos'
        ),
        pk=pk,
    )
    contexto = {
        'pedido': pedido,
        **archivos.contexto_adjuntos(
            pedido.adjuntos.all(), reverse('compras:agregar_adjunto', args=[pk])
        ),
    }
    return render(request, 'compras/pedido.html', contexto)


@require_http_methods(['GET', 'POST'])
def agregar_adjunto(request, pk):
    """COM-7: comprobante o captura del producto, porque las páginas de las tiendas desaparecen."""
    return archivos.subir(request, pedido=get_object_or_404(Pedido, pk=pk))


@require_http_methods(['GET', 'POST'])
def recibir_pedido(request, pk):
    """COM-4, D-021: cuántas llegaron de cada línea y dónde se guardan; se suman al inventario."""
    pedido = get_object_or_404(Pedido.objects.select_related('tienda'), pk=pk)
    if not pedido.se_puede_recibir:
        messages.info(request, f'El pedido ya está «{pedido.get_estado_display().lower()}».')
        return redirect(pedido)
    datos = request.POST if request.method == 'POST' else None
    formulario = FormularioRecepcion(datos)
    filas = filas_de_recepcion(pedido, datos)
    if not filas:
        messages.info(request, 'El pedido no tiene líneas: agréguelas antes de recibirlo.')
        return redirect('compras:editar', pk=pk)

    if datos is not None:
        validos = [formulario.is_valid()] + [f.is_valid() for f in filas]  # Todos los errores
        if all(validos):
            ubicaciones = Ubicacion.objects.in_bulk(
                [f.cleaned_data['ubicacion'] for f in filas if f.cleaned_data['ubicacion']]
            )
            recepciones = [
                Recepcion(
                    f.linea,
                    f.cleaned_data['cantidad'],
                    ubicaciones.get(f.cleaned_data['ubicacion']),
                )
                for f in filas
            ]
            try:
                sumadas = recibir(pedido, formulario.cleaned_data['fecha'], recepciones)
            except NoSePuedeRecibir as error:
                messages.error(request, str(error))
                return redirect(pedido)
            unidades = '1 unidad' if sumadas == 1 else f'{sumadas} unidades'
            messages.success(request, f'Se recibió el pedido. Al inventario: {unidades}.')
            return redirect(pedido)

    contexto = {
        'pedido': pedido,
        'formulario': formulario,
        'filas': filas,
        # Para el resumen de errores: cada línea con errores, enlazada a su fieldset.
        'lineas_con_errores': [(f.prefix, f.linea.componente.nombre) for f in filas if f.errors],
        'hay_ubicaciones': bool(filas[0].fields['ubicacion'].choices[1:]),
    }
    return render(request, 'compras/recibir.html', contexto)


@require_http_methods(['GET', 'POST'])
def editar(request, pk=None):
    """Crear (sin pk) o editar un pedido con sus líneas (D-020). Todo o nada (core/filas.py).

    D-021: un pedido recibido ya no cambia sus líneas: solo sus datos (nota, montos, fechas).
    """
    pedido = (
        get_object_or_404(Pedido.objects.prefetch_related(LINEAS_CON_COMPONENTE), pk=pk)
        if pk
        else Pedido()
    )
    datos = request.POST if request.method == 'POST' else None
    formulario = FormularioPedido(datos, instance=pedido)
    # D-019: un pedido nuevo puede armarse desde "por comprar" (?por_comprar=1&por_comprar=5).
    elegidos = [] if pedido.pk else _por_comprar_elegidos(datos or request.GET)
    iniciales = {LINEAS.prefijo: [_linea_propuesta(p) for p in elegidos]}
    secciones = (
        [] if pedido.recibido else filas.formsets_de([LINEAS], pedido, datos, iniciales=iniciales)
    )

    if datos is not None:
        with transaction.atomic():  # El pedido y la salida de "por comprar", juntos
            guardado = filas.guardar(formulario, secciones)
            salieron = _sacar_de_por_comprar(guardado, elegidos) if guardado else 0
    if datos is not None and guardado:
        texto = f'Se guardó el pedido «{guardado}».'
        if salieron:
            texto += f' Salieron de «por comprar»: {salieron}.'
        messages.success(request, texto)
        if filas.seguir_editando(request):
            return redirect('compras:editar', pk=guardado.pk)
        return redirect(guardado)

    contexto = {
        **filas.contexto(formulario, secciones, enviado=datos is not None),
        'pedido': pedido,
        'migas': pedido.migas() if pedido.pk else [('Pedidos', reverse('compras:lista'))],
        'actual': 'Editar' if pedido.pk else 'Nuevo pedido',
        'volver': pedido.get_absolute_url() if pedido.pk else reverse('compras:lista'),
        'por_comprar': elegidos,
    }
    return render(request, 'compras/editar.html', contexto)


def _por_comprar_elegidos(parametros):
    """Los PorComprar pedidos por id (valores inválidos se ignoran; como máximo 50)."""
    ids = [int(v) for v in parametros.getlist('por_comprar')[: filas.MAXIMO_FILAS] if v.isdigit()]
    if not ids:
        return []
    ultimas = LineaPedido.objects.exclude(url_producto='').order_by('-pedido__fecha_compra', '-pk')
    return list(
        PorComprar.objects.filter(pk__in=ids)
        .select_related('componente')
        .prefetch_related(Prefetch('componente__compras', queryset=ultimas))
    )


def _linea_propuesta(por_comprar):
    """La línea que se propone: el componente, la cantidad y el enlace de su última compra.

    El precio va vacío, no en 0: es obligatorio, así que el formulario lo pide si se olvida.
    """
    ultima = next(iter(por_comprar.componente.compras.all()), None)
    return {
        'componente': por_comprar.componente_id,
        'cantidad': por_comprar.cantidad,
        'precio_unitario': '',
        'url_producto': ultima.url_producto if ultima else '',
        'variante': ultima.variante if ultima else '',
    }


def _sacar_de_por_comprar(pedido, elegidos):
    """Saca de "por comprar" los elegidos cuyo componente quedó en el pedido."""
    en_el_pedido = set(pedido.lineas.values_list('componente_id', flat=True))
    sacar = [p.pk for p in elegidos if p.componente_id in en_el_pedido]
    PorComprar.objects.filter(pk__in=sacar).delete()
    return len(sacar)


# --- Por comprar (D-019) ---


@require_GET
def por_comprar(request):
    """Lo que falta comprar, con lo disponible hoy y el enlace de la última compra."""
    ultimas = LineaPedido.objects.exclude(url_producto='').select_related('pedido__tienda')
    items = PorComprar.objects.prefetch_related(
        Prefetch('componente', queryset=Componente.objects.con_cantidades()),
        Prefetch(
            'componente__compras',
            queryset=ultimas.order_by('-pedido__fecha_compra', '-pk'),
        ),
    )
    return render(request, 'compras/por_comprar.html', {'items': items})


@require_http_methods(['GET', 'POST'])
def anotar_por_comprar(request, componente_pk):
    """Anotar un componente en "por comprar", o cambiar su cantidad y nota si ya está."""
    componente = get_object_or_404(Componente, pk=componente_pk)
    item = PorComprar.objects.filter(componente=componente).first() or PorComprar(
        componente=componente
    )
    formulario = FormularioPorComprar(request.POST or None, instance=item)
    if request.method == 'POST' and formulario.is_valid():
        formulario.save()
        messages.success(request, f'«{componente.nombre}» está en «por comprar».')
        return redirect(componente)
    contexto = {
        'formulario': formulario,
        'componente': componente,
        'item': item,
    }
    return render(request, 'compras/anotar_por_comprar.html', contexto)


@require_http_methods(['POST'])
def quitar_por_comprar(request, pk):
    item = get_object_or_404(PorComprar.objects.select_related('componente'), pk=pk)
    item.delete()
    messages.success(request, f'«{item.componente.nombre}» salió de «por comprar».')
    return redirect('por_comprar:lista')
