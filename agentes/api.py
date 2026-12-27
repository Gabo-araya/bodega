"""La API para agentes de IA (iteración 13, D-069): JSON bajo /api/v1/, con un token.

Cada vista se declara con `@herramienta`, que hace lo común: pide `Authorization: Bearer
<token>`, revisa el permiso y el límite por minuto, deja **cada llamada en el historial**
(`AccionAgente`), también las rechazadas, y responde JSON sin caché. La vista solo devuelve
(datos, resumen) o lanza `ErrorApi`. Sin sesión ni cookies: no hay CSRF que pedir.

Paso 2: lectura (agentes/lectura.py). Paso 4: escritura **sin eliminar** (agentes/escritura.py),
solo con un token de escritura, con los mismos formularios y servicios que las páginas, y con la
dueña del token como autora en la auditoría.
"""

import json
import logging
import time
from contextlib import nullcontext
from functools import wraps

from auditlog.context import set_actor
from django.contrib.auth.decorators import login_not_required
from django.core.exceptions import RequestDataTooBig
from django.http import JsonResponse
from django.http.request import RawPostDataException
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from agentes.models import AccionAgente, Permiso, TokenAgente

logger = logging.getLogger(__name__)

LIMITE_POR_MINUTO = 60  # Por token: un agente en un bucle no satura el M720q
LIMITE_ESCRITURAS_POR_MINUTO = 10  # Un agente equivocado no llena la bitácora en un minuto
MAXIMO = 50  # Resultados por lista; si hay más, `hay_mas`
LARGO_PARAMETRO = 200  # Lo que se guarda de cada parámetro (nombre y valor) en el historial
# D-087: sin un token válido, por IP. Pasado el límite ya no se anota: el historial no se borra y
# cualquiera en la red podría llenar la base.
LIMITE_SIN_TOKEN_POR_MINUTO = 20

# nombre: (método, ruta de ejemplo, qué hace). La lista de /api/v1/ y del servidor MCP.
HERRAMIENTAS = {}


class ErrorApi(Exception):
    """`errores`: los de un formulario, {campo: [mensajes]}, para que el agente los corrija."""

    def __init__(self, estado, mensaje, errores=None):
        super().__init__(mensaje)
        self.estado, self.mensaje, self.errores = estado, mensaje, errores


def _token(request):
    tipo, _, secreto = request.headers.get('Authorization', '').partition(' ')
    token = TokenAgente.autenticar(secreto.strip()) if tipo.lower() == 'bearer' else None
    if token is None:
        raise ErrorApi(401, 'Token inválido o revocado.')
    return token


def _limitar(token, escribe):
    recientes = token.acciones.filter(cuando__gte=timezone.now() - timezone.timedelta(minutes=1))
    if recientes.count() >= LIMITE_POR_MINUTO:
        raise ErrorApi(429, f'Más de {LIMITE_POR_MINUTO} llamadas por minuto: espere un poco.')
    if escribe and recientes.exclude(metodo='GET').count() >= LIMITE_ESCRITURAS_POR_MINUTO:
        raise ErrorApi(
            429, f'Más de {LIMITE_ESCRITURAS_POR_MINUTO} cambios por minuto: espere un poco.'
        )


def _limitar_sin_token(ip):
    desde = timezone.now() - timezone.timedelta(minutes=1)
    recientes = AccionAgente.objects.filter(token=None, ip=ip, cuando__gte=desde)
    return recientes.count() >= LIMITE_SIN_TOKEN_POR_MINUTO


def _limpio(valor, largo=LARGO_PARAMETRO):
    """D-087: un texto que PostgreSQL siempre acepta, recortado. Con un carácter nulo (o medio par
    de sustitución) la fila del historial no se guardaba: la llamada quedaba sin registro y no
    contaba para el límite por minuto."""
    texto = str(valor)[:largo].replace('\x00', '')
    return texto.encode('utf-8', 'replace').decode('utf-8')


def cuerpo(request):
    """El JSON enviado, como diccionario. El tamaño lo limita DATA_UPLOAD_MAX_MEMORY_SIZE."""
    if request.content_type != 'application/json':
        raise ErrorApi(415, 'Envíe JSON (Content-Type: application/json).')
    try:
        datos = json.loads(request.body or b'{}')
    except ValueError:
        raise ErrorApi(400, 'El cuerpo no es JSON válido.') from None
    if not isinstance(datos, dict):
        raise ErrorApi(400, 'El cuerpo debe ser un objeto JSON.')
    return datos


def validar(formulario):
    """El formulario de la página, o ErrorApi(400) con sus errores."""
    if not formulario.is_valid():
        errores = {campo: [str(m) for m in lista] for campo, lista in formulario.errors.items()}
        raise ErrorApi(400, 'Datos inválidos.', errores)
    return formulario


def _parametros(request, kwargs):
    """Lo que pidió, para el historial: los de la URL y los de la ruta, limpios y recortados."""
    datos = list(kwargs.items())
    datos += [(k, request.GET.get(k, '')) for k in list(request.GET)[:10]]
    if request.method == 'POST':  # Lo que envió (paso 4): qué quiso cambiar, aunque falle
        try:
            enviado = json.loads(request.body or b'{}')
        except (ValueError, RecursionError, RawPostDataException, RequestDataTooBig):
            enviado = {}
        if isinstance(enviado, dict):
            datos += list(enviado.items())[:10]
    return {_limpio(k): _limpio(v) for k, v in datos}


def herramienta(nombre, ejemplo, descripcion, permiso=Permiso.LECTURA, metodo='GET'):
    def decorador(funcion):
        HERRAMIENTAS[nombre] = (metodo, ejemplo, descripcion)

        @login_not_required  # Sin sesión: el token es la credencial
        @csrf_exempt  # Sin cookies, no hay CSRF posible
        @wraps(funcion)
        def vista(request, *args, **kwargs):
            inicio = time.monotonic()
            token = None
            ip = request.META.get('REMOTE_ADDR') or None
            escribe = permiso == Permiso.ESCRITURA
            try:
                token = _token(request)
                if request.method != metodo:
                    raise ErrorApi(405, f'Use {metodo}.')
                if escribe and token.permiso != Permiso.ESCRITURA:
                    raise ErrorApi(403, 'Este token es de solo lectura.')
                _limitar(token, escribe)
                request.token_agente = token  # Para el índice: qué puede hacer este token
                # Lo que cambie queda en la auditoría a nombre de quien creó el token.
                autor = set_actor(token.creado_por, remote_addr=ip) if escribe else nullcontext()
                with autor:
                    datos, resumen = funcion(request, *args, **kwargs)
                estado = 201 if escribe else 200
            except ErrorApi as error:
                datos, resumen, estado = {'error': error.mensaje}, error.mensaje, error.estado
                if error.errores:
                    datos['errores'] = error.errores
                    resumen = f'{error.mensaje} {", ".join(error.errores)}'
            except Exception:
                logger.exception('Error en la herramienta %s', nombre)
                datos, resumen, estado = {'error': 'Error interno.'}, 'Error interno', 500
            anotar = True
            if token is None and _limitar_sin_token(ip):
                anotar, estado = False, 429
                datos = {'error': 'Demasiadas llamadas sin un token válido: espere un poco.'}
            if anotar:
                AccionAgente.objects.create(
                    token=token,
                    herramienta=nombre,
                    metodo=_limpio(request.method, 8),
                    ruta=_limpio(request.get_full_path(), 300),
                    # D-087: de quien no se identifica no se guarda lo que envió.
                    parametros=_parametros(request, kwargs) if token else {},
                    estado=estado,
                    resultado=_limpio(resumen, 300),
                    ip=ip,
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
