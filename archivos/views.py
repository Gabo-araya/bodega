"""Entrega de adjuntos, siempre con sesión (DOC-5): los archivos no tienen una URL pública."""

from csp.decorators import csp_update
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.db.models.functions import Coalesce
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from archivos.formularios import FormularioAdjunto, FormularioSubida
from archivos.models import Adjunto
from archivos.revision import IMAGEN
from archivos.servicios import crear_adjunto
from archivos.subidas import excedidos


def _entregar(archivo, tipo_contenido, nombre, adjunto_forzado):
    respuesta = FileResponse(
        archivo.open('rb'),
        content_type=tipo_contenido,
        as_attachment=adjunto_forzado,
        filename=nombre,
    )
    # Metodología §8.2: las descargas no quedan en el caché del navegador ni de un proxy.
    respuesta['Cache-Control'] = 'no-store'
    return respuesta


@require_GET
@csp_update({'object-src': ["'self'"]})  # El visor de PDF del navegador
def ver(request, pk):
    """Imágenes y PDF se muestran en el navegador; lo demás siempre se descarga (D-017)."""
    adjunto = get_object_or_404(Adjunto, pk=pk)
    return _entregar(
        adjunto.archivo,
        adjunto.tipo_contenido,
        adjunto.nombre_descarga,
        adjunto_forzado=adjunto.forma not in ('imagen', 'pdf'),
    )


@require_GET
def descargar(request, pk):
    adjunto = get_object_or_404(Adjunto, pk=pk)
    return _entregar(
        adjunto.archivo, adjunto.tipo_contenido, adjunto.nombre_descarga, adjunto_forzado=True
    )


# D-061: más que esto no se formatea (Markdown de 50 MB trabaría el servidor); se descarga.
LARGO_LECTURA = 1024 * 1024


@require_GET
def leer(request, pk):
    """D-061: un adjunto Markdown, formateado y saneado como la explicación de un componente
    (core.textos: nh3, código coloreado, diagramas). Sigue pudiendo descargarse."""
    adjunto = get_object_or_404(Adjunto.objects.select_related(*CON_DUENO), pk=pk)
    if not adjunto.es_markdown:
        raise Http404
    texto = None
    if adjunto.tamano <= LARGO_LECTURA:
        with adjunto.archivo.open('rb') as archivo:
            # Ya se revisó como UTF-8 al subirlo (archivos.revision); por si acaso, sin fallar.
            texto = archivo.read(LARGO_LECTURA).decode('utf-8', errors='replace')
    contexto = {
        'adjunto': adjunto,
        'texto': texto,
        'migas': adjunto.dueno.migas(),
        'volver': adjunto.url_dueno(),
        'largo_lectura': LARGO_LECTURA,
    }
    return render(request, 'archivos/leer.html', contexto)


@require_GET
def miniatura(request, pk):
    adjunto = get_object_or_404(Adjunto.objects.exclude(miniatura=''), pk=pk)
    return _entregar(adjunto.miniatura, 'image/webp', 'miniatura.webp', adjunto_forzado=False)


# --- Gestión desde la ficha del dueño ---

# Lo que se trae para Adjunto.dueno y sus migas (uno por cada models.DUENOS).
CON_DUENO = [
    'componente',
    'pedido__tienda',
    'proyecto',
    'entrada__proyecto',
    'ubicacion__padre__padre',  # D-060; su ruta sube por sus padres
]


def contexto_adjuntos(adjuntos, url_agregar, compartidos=(), url_compartidos=''):
    """Lo que necesita archivos/parciales/adjuntos.html: imágenes en galería, el resto en tabla.
    Solo los componentes tienen `compartidos`: documentos de otros que también usan (DOC-8)."""
    adjuntos = list(adjuntos)
    return {
        'imagenes': [a for a in adjuntos if a.es_imagen],
        'documentos': [a for a in adjuntos if not a.es_imagen],
        'compartidos': list(compartidos),
        'url_agregar': url_agregar,
        'url_compartidos': url_compartidos,
    }


def galeria(filtro: Q):
    """DOC-7, D-043: las imágenes que cumplen `filtro`, de la más reciente a la más antigua. La
    fecha de una foto de bitácora es la de su entrada; la de las demás, cuándo se subió."""
    return (
        Adjunto.objects.filter(filtro, forma=IMAGEN)
        .select_related('entrada__proyecto')
        .annotate(fecha_foto=Coalesce('entrada__fecha', 'creado'))
        .order_by('-fecha_foto', '-pk')
    )


def _pagina_formulario(request, formulario, titulo, dueno):
    contexto = {
        'formulario': formulario,
        'titulo': titulo,
        'migas': dueno.migas(),
        'volver': f'{dueno.get_absolute_url()}#adjuntos',
    }
    return render(request, 'archivos/formulario.html', contexto)


def subir(request, **dueno):
    """Subir un adjunto a un dueño (componente=…). La llama la vista del dueño, que ya lo
    buscó y decoró; así cada dueño nuevo (proyecto, bitácora) solo agrega su ruta."""
    (objeto,) = dueno.values()
    if request.method == 'POST':
        formulario = FormularioSubida(request.POST, request.FILES, excedidos=excedidos(request))
        if formulario.is_valid():
            datos = {
                campo: formulario.cleaned_data[campo] for campo in FormularioAdjunto.Meta.fields
            }
            try:
                adjunto = crear_adjunto(
                    formulario.cleaned_data['archivo'],
                    revisado=formulario.revisado,
                    **dueno,
                    **datos,
                )
            except ValidationError as error:
                formulario.add_error(None, error)
            else:
                messages.success(request, f'Se agregó «{adjunto.titulo}».')
                return redirect(adjunto.url_dueno())
    else:
        formulario = FormularioSubida()
    return _pagina_formulario(request, formulario, 'Agregar archivo', objeto)


# D-067: el campo que guarda la foto principal de cada dueño que la tiene.
CAMPO_PRINCIPAL = {'componente': 'foto', 'proyecto': 'portada', 'ubicacion': 'foto'}


@require_POST
def principal(request, pk):
    """D-067: la estrella. Marca la imagen como la foto principal de su dueño o, si ya lo era, se
    la quita (vuelve a usarse la primera). Con `componente`, la de ese componente: puede ser de
    otro componente que usa o de una ubicación donde está (D-065)."""
    from inventario.models import Componente  # archivos depende de inventario, no al revés

    adjunto = get_object_or_404(
        Adjunto.objects.select_related(*CON_DUENO).exclude(miniatura=''), pk=pk, forma=IMAGEN
    )
    if request.POST.get('componente', '').isdigit():
        dueno = get_object_or_404(Componente, pk=request.POST['componente'])
        if not dueno.fotos_elegibles().filter(pk=adjunto.pk).exists():
            raise Http404
        volver = f'{dueno.get_absolute_url()}#adjuntos'
    else:
        dueno = adjunto.dueno
        volver = adjunto.url_dueno()
    campo = CAMPO_PRINCIPAL.get(dueno._meta.model_name)
    if campo is None:  # Un pedido o una entrada: no aparecen en listas con foto
        raise Http404
    quitar = getattr(dueno, f'{campo}_id') == adjunto.pk
    setattr(dueno, campo, None if quitar else adjunto)
    dueno.save(update_fields=[campo])
    if quitar:
        mensaje = f'«{adjunto.titulo}» ya no es la foto principal de «{dueno}»: se usa la primera.'
    else:
        mensaje = f'«{adjunto.titulo}» es ahora la foto principal de «{dueno}».'
    messages.success(request, mensaje)
    return redirect(volver)


@require_http_methods(['GET', 'POST'])
def editar(request, pk):
    """Corregir título, tipo, texto alternativo o "publicable". El archivo no se cambia."""
    adjunto = get_object_or_404(Adjunto.objects.select_related(*CON_DUENO), pk=pk)
    formulario = FormularioAdjunto(request.POST or None, instance=adjunto)
    if request.method == 'POST' and formulario.is_valid():
        formulario.save()
        messages.success(request, f'Se guardó «{adjunto.titulo}».')
        return redirect(adjunto.url_dueno())
    return _pagina_formulario(request, formulario, f'Editar «{adjunto.titulo}»', adjunto.dueno)


@require_http_methods(['GET', 'POST'])
def quitar(request, pk):
    """GET pide confirmación; POST borra el adjunto y sus archivos."""
    adjunto = get_object_or_404(Adjunto.objects.select_related(*CON_DUENO), pk=pk)
    volver = adjunto.url_dueno()
    if request.method == 'POST':
        titulo = adjunto.titulo
        with transaction.atomic():  # Los archivos se borran al confirmar (models.borrar_archivos)
            adjunto.delete()
        messages.success(request, f'Se quitó «{titulo}».')
        return redirect(volver)
    contexto = {
        'adjunto': adjunto,
        'migas': adjunto.dueno.migas(),
        'volver': volver,
        'usan': adjunto.compartido_con.order_by('nombre'),  # DOC-8, D-046: se quita de todos
    }
    return render(request, 'archivos/quitar.html', contexto)
