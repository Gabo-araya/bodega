import logging
from urllib.parse import urlencode

from django.contrib.auth.decorators import login_not_required
from django.db import DatabaseError, connection
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

logger = logging.getLogger(__name__)


@require_GET
def inicio(request):
    return render(request, 'core/inicio.html')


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
