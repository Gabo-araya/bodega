"""La API para agentes de IA (iteración 13, D-069): JSON bajo /api/v1/, con un token.

Cada vista se declara con `@herramienta`, que hace lo común: pide `Authorization: Bearer
<token>`, revisa el permiso y el límite por minuto, deja **cada llamada en el historial**
(`AccionAgente`), también las rechazadas, y responde JSON sin caché. La vista solo devuelve
(datos, resumen) o lanza `ErrorApi`. Sin sesión ni cookies: no hay CSRF que pedir.

Paso 2: solo lectura. Lo que se lee es lo mismo que ve una persona en Bodega.
"""

import logging
import time
from functools import wraps

from django.contrib.auth.decorators import login_not_required
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from agentes.models import AccionAgente, Permiso, TokenAgente

logger = logging.getLogger(__name__)

LIMITE_POR_MINUTO = 60  # Por token: un agente en un bucle no satura el M720q
MAXIMO = 50  # Resultados por lista; si hay más, `hay_mas`
LARGO_PARAMETRO = 200  # Lo que se guarda de cada parámetro en el historial

# nombre: (método, ruta de ejemplo, qué hace). La lista de /api/v1/ y del servidor MCP.
HERRAMIENTAS = {}


class ErrorApi(Exception):
    def __init__(self, estado, mensaje):
        super().__init__(mensaje)
        self.estado, self.mensaje = estado, mensaje


def _token(request):
    tipo, _, secreto = request.headers.get('Authorization', '').partition(' ')
    token = TokenAgente.autenticar(secreto.strip()) if tipo.lower() == 'bearer' else None
    if token is None:
        raise ErrorApi(401, 'Token inválido o revocado.')
    return token


def _limitar(token):
    hace_un_minuto = timezone.now() - timezone.timedelta(minutes=1)
    if token.acciones.filter(cuando__gte=hace_un_minuto).count() >= LIMITE_POR_MINUTO:
        raise ErrorApi(429, f'Más de {LIMITE_POR_MINUTO} llamadas por minuto: espere un poco.')


def _parametros(request, kwargs):
    """Lo que pidió, para el historial: los de la URL y los de la ruta, recortados."""
    datos = {k: v for k, v in kwargs.items()}
    datos.update({k: request.GET.get(k, '')[:LARGO_PARAMETRO] for k in list(request.GET)[:10]})
    return datos


def herramienta(nombre, ejemplo, descripcion, permiso=Permiso.LECTURA, metodo='GET'):
    def decorador(funcion):
        HERRAMIENTAS[nombre] = (metodo, ejemplo, descripcion)

        @login_not_required  # Sin sesión: el token es la credencial
        @csrf_exempt  # Sin cookies, no hay CSRF posible
        @wraps(funcion)
        def vista(request, *args, **kwargs):
            inicio = time.monotonic()
            token = None
            try:
                token = _token(request)
                if request.method != metodo:
                    raise ErrorApi(405, f'Use {metodo}.')
                if permiso == Permiso.ESCRITURA and token.permiso != Permiso.ESCRITURA:
                    raise ErrorApi(403, 'Este token es de solo lectura.')
                _limitar(token)
                datos, resumen = funcion(request, *args, **kwargs)
                estado = 200
            except ErrorApi as error:
                datos, resumen, estado = {'error': error.mensaje}, error.mensaje, error.estado
            except Exception:
                logger.exception('Error en la herramienta %s', nombre)
                datos, resumen, estado = {'error': 'Error interno.'}, 'Error interno', 500
            AccionAgente.objects.create(
                token=token,
                herramienta=nombre,
                metodo=request.method[:8],
                ruta=request.get_full_path()[:300],
                parametros=_parametros(request, kwargs),
                estado=estado,
                resultado=str(resumen)[:300],
                ip=request.META.get('REMOTE_ADDR') or None,
                duracion_ms=int((time.monotonic() - inicio) * 1000),
            )
            if token is not None:
                TokenAgente.objects.filter(pk=token.pk).update(ultimo_uso=timezone.now())
            respuesta = JsonResponse(
                datos, status=estado, json_dumps_params={'ensure_ascii': False}
            )
            respuesta['Cache-Control'] = 'no-store'
            if estado == 401:
                respuesta['WWW-Authenticate'] = 'Bearer'
            return respuesta

        return vista

    return decorador


# --- Utilidades ---


def _url(request, objeto):
    return request.build_absolute_uri(objeto.get_absolute_url())


def _lista(consulta, convertir):
    objetos = list(consulta[: MAXIMO + 1])
    return [convertir(o) for o in objetos[:MAXIMO]], len(objetos) > MAXIMO


def _obtener(consulta, pk, que):
    objeto = consulta.filter(pk=pk).first()
    if objeto is None:
        raise ErrorApi(404, f'No existe {que} {pk}.')
    return objeto
