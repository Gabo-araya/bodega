"""Iteración 13, paso 2: la API de lectura para agentes (D-069)."""

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from agentes import api
from agentes.models import AccionAgente, Permiso, TokenAgente
from archivos.servicios import crear_adjunto
from compras.models import LineaPedido, Pedido, PorComprar, Tienda
from inventario.models import Categoria, Componente, Existencia, Ubicacion
from proyectos.models import EntradaBitacora, Material, Proyecto

pytestmark = pytest.mark.django_db


@pytest.fixture
def secreto(admin):
    return TokenAgente.crear('Claude', Permiso.LECTURA, admin)[1]


@pytest.fixture
def get(client, secreto):
    def pedir(url, **parametros):
        return client.get(url, parametros, HTTP_AUTHORIZATION=f'Bearer {secreto}')

    return pedir


@pytest.fixture
def taller():
    estante = Ubicacion.objects.create(nombre='Estante')
    caja = Ubicacion.objects.create(nombre='Caja azul', padre=estante)
    esp = Componente.objects.create(
        nombre='ESP32-C3', modelo='C3', categoria=Categoria.objects.first(), cantidad_minima=5
    )
    Existencia.objects.create(componente=esp, ubicacion=caja, cantidad=3)
    esp.especificaciones.create(nombre='Voltaje', valor='3,3', unidad='V')
    crear_adjunto(
        SimpleUploadedFile('n.md', b'# Notas'), componente=esp, titulo='Notas', tipo='otro'
    )
    riego = Proyecto.objects.create(nombre='Riego', estado='en_curso')
    Material.objects.create(proyecto=riego, componente=esp, cantidad=10)
    EntradaBitacora.objects.create(proyecto=riego, texto='La bomba arranca con 5 V')
    pedido = Pedido.objects.create(tienda=Tienda.objects.create(nombre='Tienda de prueba'))
    LineaPedido.objects.create(pedido=pedido, componente=esp, cantidad=10, precio_unitario=2)
    PorComprar.objects.create(componente=esp, cantidad=2)
    return {'estante': estante, 'caja': caja, 'esp': esp, 'riego': riego, 'pedido': pedido}


# --- Acceso e historial ---


def test_sin_token_401_y_queda_en_el_historial(client):
    r = client.get('/api/v1/')
    assert r.status_code == 401 and r['WWW-Authenticate'] == 'Bearer'
    assert r.json() == {'error': 'Token inválido o revocado.'}
    accion = AccionAgente.objects.get()
    assert accion.token is None and accion.estado == 401 and accion.herramienta == 'indice'


@pytest.mark.parametrize('cabecera', ['Bearer bdg_falso', 'Basic xyz', 'bdg_sin_tipo', ''])
def test_tokens_malos(client, cabecera):
    assert client.get('/api/v1/', HTTP_AUTHORIZATION=cabecera).status_code == 401


def test_revocado_no_entra(client, admin):
    token, secreto = TokenAgente.crear('Claude', Permiso.LECTURA, admin)
    token.revocar()
    assert client.get('/api/v1/', HTTP_AUTHORIZATION=f'Bearer {secreto}').status_code == 401


def test_cada_llamada_queda_registrada(get, taller):
    r = get('/api/v1/buscar/', q='esp32')
    assert r.status_code == 200 and r['Cache-Control'] == 'no-store'
    accion = AccionAgente.objects.get()
    assert accion.token.nombre == 'Claude' and accion.herramienta == 'buscar'
    assert accion.parametros == {'q': 'esp32'} and accion.estado == 200
    assert accion.resultado.endswith('resultados') and accion.ip == '127.0.0.1'
    assert TokenAgente.objects.get().ultimo_uso is not None


def test_una_sesion_no_sirve(cliente_admin):
    """La API no acepta la sesión del navegador: solo el token."""
    assert cliente_admin.get('/api/v1/').status_code == 401


def test_solo_get_por_ahora(client, secreto):
    r = client.post('/api/v1/buscar/', HTTP_AUTHORIZATION=f'Bearer {secreto}')
    assert r.status_code == 405 and AccionAgente.objects.get().estado == 405


def test_limite_por_minuto(get, monkeypatch):
    monkeypatch.setattr(api, 'LIMITE_POR_MINUTO', 3)
    estados = [get('/api/v1/').status_code for _ in range(5)]
    assert estados == [200, 200, 200, 429, 429]


def test_un_error_interno_queda_registrado(get, monkeypatch):
    from core import ayuda

    def falla():
        raise RuntimeError('x')

    monkeypatch.setattr(ayuda, 'temas', falla)
    r = get('/api/v1/ayuda/')
    assert r.status_code == 500 and r.json() == {'error': 'Error interno.'}
    assert AccionAgente.objects.get().estado == 500


# --- Herramientas ---


def test_indice(get):
    nombres = {h['nombre'] for h in get('/api/v1/').json()['herramientas']}
    assert {'buscar', 'componente', 'ubicacion', 'por_comprar', 'proyecto', 'ayuda'} <= nombres


def test_buscar(get, taller):
    datos = get('/api/v1/buscar/', q='ESP32').json()
    grupo = next(g for g in datos['grupos'] if g['grupo'] == 'Componentes')
    assert grupo['resultados'][0]['titulo'] == 'ESP32-C3'
    assert grupo['resultados'][0]['url'] == f'http://testserver/inventario/{taller["esp"].pk}/'
    assert get('/api/v1/buscar/', q='e').status_code == 400


def test_componentes_y_donde(get, taller):
    datos = get('/api/v1/componentes/', q='esp').json()
    (c,) = datos['componentes']
    assert c['nombre'] == 'ESP32-C3' and c['disponible'] == 3
    assert c['donde'] == [
        {
            'existencia_id': taller['esp'].existencias.get().pk,
            'ubicacion': 'Estante › Caja azul',
            'ubicacion_id': taller['caja'].pk,
            'cantidad': 3,
            'estado': 'Nuevo',
        }
    ]
    assert get('/api/v1/componentes/', stock='pocos').json()['componentes'][0]['id'] == c['id']
    assert get('/api/v1/componentes/', ubicacion='x').status_code == 400


def test_componente(get, taller):
    c = get(f'/api/v1/componentes/{taller["esp"].pk}/').json()
    assert c['especificaciones'] == [{'nombre': 'Voltaje', 'valor': '3,3', 'unidad': 'V'}]
    assert c['archivos'][0]['url'].endswith('/leer/') and c['archivos'][0]['de'] == 'propio'
    assert c['en_proyectos'][0]['proyecto'] == 'Riego' and c['por_comprar'] == 2
    assert c['compras'][0]['cantidad'] == 10
    assert get('/api/v1/componentes/99999/').status_code == 404


def test_ubicaciones_y_que_hay(get, taller):
    rutas = [u['ruta'] for u in get('/api/v1/ubicaciones/').json()['ubicaciones']]
    assert rutas == ['Estante', 'Estante › Caja azul']
    # Lo de adentro también cuenta.
    datos = get(f'/api/v1/ubicaciones/{taller["estante"].pk}/').json()
    assert datos['contenido'][0]['componente'] == 'ESP32-C3'
    # D-070: la url lleva a lo que hay ahí.
    assert datos['url'] == f'http://testserver/inventario/?ubicacion={taller["estante"].pk}'


def test_por_comprar_pedidos(get, taller):
    fila = get('/api/v1/por-comprar/').json()['por_comprar'][0]
    assert fila['componente'] == 'ESP32-C3' and fila['comprar'] >= 2
    assert fila['para_proyectos'] == [{'proyecto': 'Riego', 'cantidad': 10}]
    pedido = get('/api/v1/pedidos/').json()['pedidos'][0]
    assert pedido['tienda'] == 'Tienda de prueba' and pedido['lineas'][0]['cantidad'] == 10


def test_proyectos_proyecto_y_bitacora(get, taller):
    pk = taller['riego'].pk
    assert get('/api/v1/proyectos/', q='rieg').json()['proyectos'][0]['id'] == pk
    p = get(f'/api/v1/proyectos/{pk}/').json()
    assert p['materiales'][0]['situacion'] == 'Considerado'
    assert p['faltan'][0]['falta'] == 7  # Necesita 10, hay 3
    entradas = get(f'/api/v1/proyectos/{pk}/bitacora/').json()['entradas']
    assert 'bomba' in entradas[0]['texto']


def test_ayuda(get):
    temas = get('/api/v1/ayuda/').json()['temas']
    assert temas[0]['tema'] == 'primeros-pasos'
    assert '## La ficha' in get('/api/v1/ayuda/inventario/').json()['texto']
    assert get('/api/v1/ayuda/no-existe/').status_code == 404


def test_consultas_acotadas(get, taller, django_assert_max_num_queries):
    with django_assert_max_num_queries(30):
        get(f'/api/v1/componentes/{taller["esp"].pk}/')
