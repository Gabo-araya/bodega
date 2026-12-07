"""Cliente de la API de Bodega (iteración 13, D-069), solo con la biblioteca estándar.

Lo usa el servidor MCP (servidor.py) y lo prueban los tests de Bodega sin instalar el SDK de MCP.
Nunca lanza por un error de la API: devuelve {'error': ..., 'estado': ...}, para que el agente
lo lea y le explique a la persona qué pasó.
"""

import json
import os
import stat
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

TIEMPO_MAXIMO = 20  # Segundos
# El token va en un archivo propio con permisos 600, no en la configuración de Claude Code.
ARCHIVO_TOKEN = Path.home() / '.config' / 'bodega' / 'token'


def leer_token(archivo=None):
    """BODEGA_TOKEN o, si no está, el archivo (BODEGA_TOKEN_ARCHIVO o ~/.config/bodega/token).

    Se niega a usar un archivo que otros usuarios del equipo puedan leer.
    """
    if token := os.environ.get('BODEGA_TOKEN', '').strip():
        return token
    archivo = Path(archivo or os.environ.get('BODEGA_TOKEN_ARCHIVO') or ARCHIVO_TOKEN)
    if not archivo.is_file():
        return ''
    if archivo.stat().st_mode & (stat.S_IRWXG | stat.S_IRWXO):
        raise SystemExit(f'{archivo} lo pueden leer otros usuarios: chmod 600 {archivo}')
    return archivo.read_text().strip()


class Cliente:
    def __init__(self, url=None, token=None):
        self.url = (url or os.environ.get('BODEGA_URL') or 'http://localhost:8001/').rstrip('/')
        self.token = token if token is not None else leer_token()
        if not self.token:
            raise SystemExit(
                f'Falta el token: cree uno en Bodega (Config › Agentes) y guárdelo en '
                f'{ARCHIVO_TOKEN} con permisos 600 (ver mcp_bodega/README.md).'
            )
        if not self.url.startswith(('http://', 'https://')):
            raise SystemExit('BODEGA_URL debe empezar con http:// o https://.')

    def get(self, ruta, **parametros):
        """GET /api/v1/<ruta>, sin los parámetros vacíos. El resultado ya convertido de JSON."""
        consulta = urllib.parse.urlencode(
            {k: v for k, v in parametros.items() if v not in (None, '')}
        )
        return self._pedir(ruta + (f'?{consulta}' if consulta else ''))

    def post(self, ruta, datos):
        """POST /api/v1/<ruta> con `datos` en JSON, sin los vacíos (paso 4: escribir)."""
        datos = {k: v for k, v in datos.items() if v not in (None, '', [])}
        return self._pedir(ruta, json.dumps(datos).encode())

    def _pedir(self, ruta, cuerpo=None):
        cabeceras = {'Authorization': f'Bearer {self.token}', 'Accept': 'application/json'}
        if cuerpo is not None:
            cabeceras['Content-Type'] = 'application/json'
        # La dirección la arma este cliente con BODEGA_URL (http o https, revisado arriba).
        pedido = urllib.request.Request(  # noqa: S310
            f'{self.url}/api/v1/{ruta.lstrip("/")}', data=cuerpo, headers=cabeceras
        )
        try:
            with urllib.request.urlopen(pedido, timeout=TIEMPO_MAXIMO) as respuesta:  # noqa: S310
                return json.loads(respuesta.read().decode())
        except urllib.error.HTTPError as error:
            try:
                datos = json.loads(error.read().decode())
            except ValueError:
                datos = {'error': error.reason}
            return {'error': datos.get('error', str(error.reason)), 'estado': error.code}
        except (urllib.error.URLError, TimeoutError) as error:
            return {'error': f'No se pudo llegar a Bodega en {self.url}: {error}', 'estado': None}
