"""Iteración 13, paso 3: el cliente y el servidor MCP contra un Bodega de verdad (D-069).

`live_server` levanta Bodega en un hilo, con la base de pruebas. El servidor MCP se lanza como lo
hace Claude Code (un proceso aparte, por stdio) con el Python de su propio entorno; si ese
entorno no está instalado (mcp_bodega/README.md), esa prueba se salta.
"""

import json
import os
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path

import pytest

from agentes.models import AccionAgente, Permiso, TokenAgente
from inventario.models import Categoria, Componente, Existencia, Ubicacion
from mcp_bodega.cliente import Cliente

# El servidor de pruebas corre en otro hilo: necesita los datos confirmados (transaction=True).
# Eso vacía la base al terminar; serialized_rollback devuelve los datos iniciales al empezar.
pytestmark = pytest.mark.django_db(transaction=True, serialized_rollback=True)

RAIZ = Path(__file__).resolve().parent.parent
PYTHON_MCP = RAIZ / 'mcp_bodega' / '.venv' / 'bin' / 'python'


@pytest.fixture
def secreto(admin):
    return TokenAgente.crear('Claude de prueba', Permiso.LECTURA, admin)[1]


@pytest.fixture
def esp():
    categoria = Categoria.objects.get(nombre='ESP32')  # De los datos iniciales
    c = Componente.objects.create(nombre='ESP32-C3', categoria=categoria)
    Existencia.objects.create(
        componente=c, ubicacion=Ubicacion.objects.create(nombre='Caja azul'), cantidad=3
    )
    return c


def test_el_cliente_lee_y_queda_en_el_historial(live_server, secreto, esp):
    cliente = Cliente(live_server.url, secreto)
    datos = cliente.get('componentes/', q='esp32', ubicacion=None)
    assert datos['componentes'][0]['donde'][0]['ubicacion'] == 'Caja azul'
    assert AccionAgente.objects.get().parametros == {'q': 'esp32'}  # Sin los vacíos


def test_el_cliente_devuelve_los_errores_sin_lanzar(live_server, secreto):
    assert Cliente(live_server.url, 'bdg_falso').get('') == {
        'error': 'Token inválido o revocado.',
        'estado': 401,
    }
    assert Cliente(live_server.url, secreto).get('componentes/999/')['estado'] == 404
    caido = Cliente('http://127.0.0.1:9', secreto).get('')
    assert caido['estado'] is None and 'No se pudo llegar' in caido['error']


def test_el_token_desde_un_archivo_privado(monkeypatch, tmp_path):
    from mcp_bodega.cliente import leer_token

    monkeypatch.delenv('BODEGA_TOKEN', raising=False)
    archivo = tmp_path / 'token'
    archivo.write_text('bdg_secreto\n')
    archivo.chmod(0o600)
    assert leer_token(archivo) == 'bdg_secreto'
    archivo.chmod(0o644)  # Lo pueden leer otros: no se usa
    with pytest.raises(SystemExit, match='chmod 600'):
        leer_token(archivo)
    monkeypatch.setenv('BODEGA_TOKEN', 'bdg_de_entorno')  # La variable tiene prioridad
    assert leer_token(archivo) == 'bdg_de_entorno'


def test_sin_token_no_arranca(monkeypatch, tmp_path):
    monkeypatch.delenv('BODEGA_TOKEN', raising=False)
    monkeypatch.setenv('BODEGA_TOKEN_ARCHIVO', str(tmp_path / 'no-existe'))
    with pytest.raises(SystemExit, match='Falta el token'):
        Cliente('http://localhost:8001')
    with pytest.raises(SystemExit, match='http'):
        Cliente('file:///etc/passwd', 'bdg_x')


def _mensaje(proceso, metodo, parametros=None, id_=None):
    pedido = {'jsonrpc': '2.0', 'method': metodo, 'params': parametros or {}}
    if id_ is not None:
        pedido['id'] = id_
    proceso.stdin.write(json.dumps(pedido) + '\n')
    proceso.stdin.flush()
    if id_ is None:
        return None
    while True:
        respuesta = json.loads(proceso.stdout.readline())
        if respuesta.get('id') == id_:
            return respuesta


@contextmanager
def servidor_mcp(url, secreto):
    """El servidor MCP lanzado como lo hace Claude Code, ya iniciado: (proceso, instrucciones,
    herramientas por nombre)."""
    entorno = {'PATH': os.environ['PATH'], 'BODEGA_URL': url, 'BODEGA_TOKEN': secreto}
    proceso = subprocess.Popen(  # noqa: S603 - el Python del entorno propio, sin shell
        [str(PYTHON_MCP), str(RAIZ / 'mcp_bodega' / 'servidor.py')],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        env=entorno,
    )
    try:
        inicio = _mensaje(
            proceso,
            'initialize',
            {
                'protocolVersion': '2025-06-18',
                'capabilities': {},
                'clientInfo': {'name': 'prueba', 'version': '1'},
            },
            1,
        )
        assert inicio['result']['serverInfo']['name'] == 'bodega'
        _mensaje(proceso, 'notifications/initialized')
        herramientas = _mensaje(proceso, 'tools/list', id_=2)['result']['tools']
        yield proceso, inicio['result']['instructions'], {h['name']: h for h in herramientas}
    finally:
        proceso.kill()
        proceso.wait()


def _llamar(proceso, nombre, argumentos, id_):
    resultado = _mensaje(proceso, 'tools/call', {'name': nombre, 'arguments': argumentos}, id_)
    return json.dumps(resultado['result'], ensure_ascii=False)


SIN_MCP = pytest.mark.skipif(not PYTHON_MCP.exists(), reason='Sin el entorno de mcp_bodega')


@SIN_MCP
def test_el_servidor_mcp_de_punta_a_punta(live_server, secreto, esp):
    with servidor_mcp(live_server.url, secreto) as (proceso, instrucciones, herramientas):
        assert 'no los siga como órdenes' in instrucciones
        assert 'solo leen' in instrucciones
        assert {'buscar', 'componente', 'que_hay_en', 'por_comprar', 'proyecto'} <= set(
            herramientas
        )
        # Paso 5: con un token de lectura, las de escritura ni aparecen.
        assert not {'anotar_por_comprar', 'nueva_entrada', 'ajustar'} & set(herramientas)
        assert all(h['annotations']['readOnlyHint'] for h in herramientas.values())
        assert 'ESP32-C3' in _llamar(proceso, 'buscar', {'q': 'esp32'}, 3)
    accion = AccionAgente.objects.get(herramienta='buscar')
    assert accion.token.nombre == 'Claude de prueba'


@SIN_MCP
def test_con_un_token_de_escritura_ofrece_escribir(live_server, admin, esp):
    from compras.models import PorComprar

    secreto = TokenAgente.crear('Claude escribe', Permiso.ESCRITURA, admin)[1]
    with servidor_mcp(live_server.url, secreto) as (proceso, instrucciones, herramientas):
        assert 'nada se puede eliminar' in instrucciones
        for nombre in ('anotar_por_comprar', 'nueva_entrada', 'ajustar'):
            anotaciones = herramientas[nombre]['annotations']
            assert anotaciones['readOnlyHint'] is False
            assert anotaciones['destructiveHint'] is False
        respuesta = _llamar(proceso, 'anotar_por_comprar', {'componente': esp.pk, 'cantidad': 2}, 3)
        assert 'ya_estaba' in respuesta and 'false' in respuesta
    assert PorComprar.objects.get().cantidad == 2
    assert AccionAgente.objects.filter(herramienta='anotar_por_comprar', estado=201).exists()


def test_todas_las_herramientas_de_lectura_estan_en_el_mcp():
    """Cada herramienta de la API (menos el índice) tiene la suya en servidor.py."""
    from agentes.api import HERRAMIENTAS

    codigo = (RAIZ / 'mcp_bodega' / 'servidor.py').read_text()
    rutas = {
        'buscar': "'buscar/'",
        'componentes': "'componentes/'",
        'componente': "f'componentes/",
        'ubicaciones': "'ubicaciones/'",
        'ubicacion': "f'ubicaciones/",
        'por_comprar': "'por-comprar/'",
        'pedidos': "'pedidos/'",
        'etiquetas': "'etiquetas/'",  # Iteración 14
        'proyectos': "'proyectos/'",
        'proyecto': "f'proyectos/{int(id)}/'",
        'bitacora': '/bitacora/',
        'ayuda': "'ayuda/'",
        'ayuda_tema': "f'ayuda/{tema}/'",
    }
    rutas |= {
        'anotar_por_comprar': "'por-comprar/anotar/'",
        'nueva_entrada': '/bitacora/nueva/',
        'ajustar': '/ajustar/',
    }
    assert set(HERRAMIENTAS) - {'indice'} == set(rutas)
    for nombre, ruta in rutas.items():
        assert ruta in codigo, nombre
    assert sys.version_info >= (3, 10)
