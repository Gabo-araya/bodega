import logging
from urllib.parse import urlencode

from csp.constants import SELF, UNSAFE_INLINE
from csp.decorators import csp_replace
from django.contrib.auth.decorators import login_not_required
from django.db import DatabaseError, connection
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.clickjacking import xframe_options_sameorigin
from django.views.decorators.http import require_GET, require_POST

from core import ayuda as ayuda_
from core import busqueda, exportar_sqlite
from core import mapa as mapa_
from core.inicio import resumen
from core.listas import LARGO_BUSQUEDA

logger = logging.getLogger(__name__)


@require_GET
def inicio(request):
    """BUS-2: lo que está pasando en el taller (core/inicio.py)."""
    return render(request, 'core/inicio.html', resumen())


@require_GET
def config(request):
    """D-052: lo que se configura una vez: el tema, los árboles, las tiendas, la base y el admin."""
    temas = [('auto', 'Automático, como el sistema'), ('light', 'Claro'), ('dark', 'Oscuro')]
    return render(request, 'core/config.html', {'temas': temas})


@require_GET
def ayuda(request):
    """P11, D-068: los temas de la ayuda (core/ayuda.py)."""
    contexto = {'temas': ayuda_.temas(), 'propios': ayuda_.propios()}  # D-078
    return render(request, 'core/ayuda.html', contexto)


@require_GET
def ayuda_tema(request, slug):
    temas = ayuda_.todos()  # D-078: también los propios, al final
    tema = ayuda_.tema(slug)
    if tema is None:
        raise Http404
    i = temas.index(tema)
    contexto = {
        'tema': tema,
        'notas': '' if tema.propio else ayuda_.notas(slug),
        'temas': temas,
        'anterior': temas[i - 1] if i > 0 else None,
        'siguiente': temas[i + 1] if i + 1 < len(temas) else None,
    }
    return render(request, 'core/ayuda_tema.html', contexto)


@require_GET
def mapa(request):
    """P11, D-068: el mapa del sitio (core/mapa.py)."""
    contexto = {'secciones': mapa_.SECCIONES, 'dentro': mapa_.DENTRO_DE_CADA_UNO}
    return render(request, 'core/mapa.html', contexto)


@require_GET
def buscar(request):
    """BUS-1: buscar en todo Bodega (core/busqueda.py). El texto viaja en la URL (?q=)."""
    texto = request.GET.get('q', '')[:LARGO_BUSQUEDA].strip()
    grupos = busqueda.buscar(texto)
    contexto = {
        'texto': texto,
        'grupos': grupos,
        'total': sum(len(g.resultados) for g in grupos),
        'hay_mas': any(g.hay_mas for g in grupos),
        'corto': 0 < len(texto) < busqueda.LARGO_MINIMO,
        'largo_busqueda': LARGO_BUSQUEDA,
    }
    return render(request, 'core/buscar.html', contexto)


@require_GET
@xframe_options_sameorigin
@csp_replace({'style-src': [SELF, UNSAFE_INLINE], 'frame-ancestors': [SELF]})
def marco_diagramas(request):
    """DOC-4, D-041: el marco oculto que dibuja los diagramas Mermaid de la página que lo
    contiene (static/js/diagramas.js). Es la única página con estilos en línea, que Mermaid
    necesita; no muestra contenido propio y solo la puede contener una página de Bodega."""
    return render(request, 'core/marco_diagramas.html')


@require_POST  # D-027: un enlace o una imagen ajena no la disparan (con CSRF)
def descargar_base(request):
    """D-027: la base en SQLite, solo datos, para consultarla fuera de Bodega."""
    datos = exportar_sqlite.exportar()
    respuesta = HttpResponse(datos, content_type='application/vnd.sqlite3')
    nombre = f'bodega-{timezone.localtime():%Y-%m-%d-%H%M}.sqlite3'
    respuesta['Content-Disposition'] = f'attachment; filename="{nombre}"'
    respuesta['Cache-Control'] = 'no-store'
    return respuesta


@require_GET
def provisional(request, seccion):
    """Sección del menú que llega en una iteración futura (core/menu.py)."""
    return render(request, 'core/provisional.html', {'seccion': seccion})


@login_not_required  # Pública: la usa el HEALTHCHECK de Docker (DECISIONES.md, vistas públicas)
@never_cache
@require_GET
def salud(request):
    """Responde 200 si la base de datos contesta; si no, 503 sin detalles internos."""
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
    except DatabaseError:
        logger.exception('Falla el health check: la base de datos no responde')
        return JsonResponse({'estado': 'error'}, status=503)
    return JsonResponse({'estado': 'ok'})


@login_not_required  # Solo redirige a /entrar/, que es pública
@require_GET
def admin_entrar(request):
    """Una sola puerta de entrada: el login del admin lleva al login propio, conservando `next`.

    Así la protección de axes, la plantilla accesible y los mensajes son los mismos.
    """
    url = reverse('entrar')
    destino = request.GET.get('next', '')
    if destino and url_has_allowed_host_and_scheme(
        destino, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        url = f'{url}?{urlencode({"next": destino})}'
    return redirect(url)
