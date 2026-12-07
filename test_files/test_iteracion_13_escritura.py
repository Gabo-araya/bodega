"""Iteración 13, paso 4: la API de escritura para agentes, sin eliminar (D-069)."""

import json

import pytest
from auditlog.models import LogEntry

from agentes import api
from agentes.models import AccionAgente, Permiso, TokenAgente
from compras.models import PorComprar
from inventario.models import AjusteInventario, Categoria, Componente, Existencia, Ubicacion
from proyectos.models import EntradaBitacora, Material, Proyecto

pytestmark = pytest.mark.django_db


@pytest.fixture
def escribir(client, admin):
    secreto = TokenAgente.crear('Claude escribe', Permiso.ESCRITURA, admin)[1]

    def enviar(url, datos, secreto=secreto):
        return client.post(
            url, json.dumps(datos), content_type='application/json',
            HTTP_AUTHORIZATION=f'Bearer {secreto}',
        )  # fmt: skip

    return enviar


@pytest.fixture
def taller():
    esp = Componente.objects.create(nombre='ESP32', categoria=Categoria.objects.first())
    existencia = Existencia.objects.create(
        componente=esp, ubicacion=Ubicacion.objects.create(nombre='Caja'), cantidad=5
    )
    riego = Proyecto.objects.create(nombre='Riego')
    Material.objects.create(proyecto=riego, componente=esp, cantidad=1)
    return {'esp': esp, 'existencia': existencia, 'riego': riego}


# --- Acceso ---


def test_un_token_de_lectura_no_escribe(escribir, admin, taller):
    lectura = TokenAgente.crear('Solo lee', Permiso.LECTURA, admin)[1]
    datos = {'componente': taller['esp'].pk, 'cantidad': 2}
    r = escribir('/api/v1/por-comprar/anotar/', datos, secreto=lectura)
    assert r.status_code == 403 and r.json() == {'error': 'Este token es de solo lectura.'}
    assert not PorComprar.objects.exists()
    accion = AccionAgente.objects.get()  # Queda en el historial, con lo que quiso hacer
    assert accion.estado == 403 and accion.parametros['cantidad'] == '2'


def test_get_no_escribe(client, admin):
    secreto = TokenAgente.crear('Claude escribe', Permiso.ESCRITURA, admin)[1]
    r = client.get('/api/v1/por-comprar/anotar/', HTTP_AUTHORIZATION=f'Bearer {secreto}')
    assert r.status_code == 405


def test_solo_json(client, admin, taller):
    secreto = TokenAgente.crear('Claude escribe', Permiso.ESCRITURA, admin)[1]
    r = client.post(
        '/api/v1/por-comprar/anotar/', {'componente': taller['esp'].pk},
        HTTP_AUTHORIZATION=f'Bearer {secreto}',
    )  # fmt: skip
    assert r.status_code == 415


@pytest.mark.parametrize('cuerpo', ['no es json', '[1, 2]'])
def test_json_malo(client, admin, cuerpo):
    secreto = TokenAgente.crear('Claude escribe', Permiso.ESCRITURA, admin)[1]
    r = client.post(
        '/api/v1/por-comprar/anotar/', cuerpo, content_type='application/json',
        HTTP_AUTHORIZATION=f'Bearer {secreto}',
    )  # fmt: skip
    assert r.status_code == 400


def test_limite_de_escrituras(escribir, taller, monkeypatch):
    monkeypatch.setattr(api, 'LIMITE_ESCRITURAS_POR_MINUTO', 2)
    datos = {'componente': taller['esp'].pk, 'cantidad': 1}
    estados = [escribir('/api/v1/por-comprar/anotar/', datos).status_code for _ in range(3)]
    assert estados == [201, 201, 429]


def test_no_hay_como_eliminar():
    """D-069: ninguna herramienta borra: ni DELETE ni «quitar»."""
    nombres = ' '.join(api.HERRAMIENTAS)
    assert all(m in ('GET', 'POST') for m, _, _ in api.HERRAMIENTAS.values())
    assert not any(p in nombres for p in ('quitar', 'borrar', 'eliminar'))


# --- Por comprar ---


def test_anotar_y_cambiar_por_comprar(escribir, taller, admin):
    url = '/api/v1/por-comprar/anotar/'
    r = escribir(url, {'componente': taller['esp'].pk, 'cantidad': 3, 'nota': 'Para el riego'})
    assert r.status_code == 201 and r.json()['ya_estaba'] is False
    r = escribir(url, {'componente': taller['esp'].pk, 'cantidad': 4})
    assert r.json()['ya_estaba'] is True
    assert PorComprar.objects.get().cantidad == 4
    # La auditoría lo deja a nombre de quien creó el token.
    assert LogEntry.objects.get_for_object(PorComprar.objects.get()).first().actor == admin


@pytest.mark.parametrize(
    ('datos', 'error'),
    [({'cantidad': 2}, 'Falta «componente»'), ({'componente': 99999}, 'No existe')],
)
def test_anotar_sin_componente(escribir, datos, error):
    r = escribir('/api/v1/por-comprar/anotar/', datos)
    assert r.status_code in (400, 404) and error in r.json()['error']


def test_anotar_con_cantidad_mala_devuelve_los_errores(escribir, taller):
    r = escribir('/api/v1/por-comprar/anotar/', {'componente': taller['esp'].pk, 'cantidad': 0})
    assert r.status_code == 400 and 'cantidad' in r.json()['errores']
    assert AccionAgente.objects.get().resultado.startswith('Datos inválidos. cantidad')


# --- Bitácora ---


def test_nueva_entrada(escribir, taller):
    pk = taller['riego'].pk
    r = escribir(
        f'/api/v1/proyectos/{pk}/bitacora/nueva/',
        {
            'tipo': 'error',
            'titulo': 'Se reinicia',
            'texto': 'Al activar la bomba',
            'sintoma': 'Se reinicia',
            'causa': 'Caída de tensión',
            'solucion': 'Condensador de 470 µF',
            'componentes': [taller['esp'].pk],
            'publicable': True,  # Se ignora
        },
    )
    assert r.status_code == 201, r.json()
    e = EntradaBitacora.objects.get()
    assert e.tipo == 'error' and e.causa == 'Caída de tensión' and not e.publicable
    assert list(e.componentes.all()) == [taller['esp']]
    assert r.json()['url'].endswith(e.get_absolute_url())


def test_la_entrada_solo_cita_lo_del_proyecto(escribir, taller):
    ajeno = Componente.objects.create(nombre='Ajeno', categoria=Categoria.objects.first())
    r = escribir(
        f'/api/v1/proyectos/{taller["riego"].pk}/bitacora/nueva/',
        {'texto': 'x', 'componentes': [ajeno.pk]},
    )
    assert r.status_code == 400 and 'componentes' in r.json()['errores']
    assert not EntradaBitacora.objects.exists()


# --- Ajustar ---


def test_ajustar_con_motivo_y_nota(escribir, taller):
    e = taller['existencia']
    r = escribir(
        f'/api/v1/existencias/{e.pk}/ajustar/',
        {'sentido': 'salen', 'cantidad': 2, 'motivo': 'usado', 'nota': 'Para un prototipo'},
    )
    assert r.status_code == 201 and r.json()['queda'] == 3
    ajuste = AjusteInventario.objects.get()
    assert ajuste.diferencia == -2 and ajuste.nota == 'Para un prototipo'


@pytest.mark.parametrize(
    ('datos', 'campo_o_mensaje'),
    [
        ({'sentido': 'salen', 'cantidad': 1, 'motivo': 'usado'}, 'nota'),  # Siempre con nota
        ({'sentido': 'salen', 'cantidad': 9, 'motivo': 'usado', 'nota': 'x'}, 'hay 5'),
        ({'sentido': 'entran', 'cantidad': 1, 'motivo': 'roto', 'nota': 'x'}, 'saca unidades'),
        ({'sentido': 'salen', 'cantidad': 1, 'motivo': 'instalado', 'nota': 'x'}, 'motivo'),
    ],
)
def test_ajustes_que_no_se_aceptan(escribir, taller, datos, campo_o_mensaje):
    r = escribir(f'/api/v1/existencias/{taller["existencia"].pk}/ajustar/', datos)
    assert r.status_code == 400
    respuesta = r.json()
    assert campo_o_mensaje in respuesta.get('errores', {}) or campo_o_mensaje in respuesta['error']
    taller['existencia'].refresh_from_db()
    assert taller['existencia'].cantidad == 5 and not AjusteInventario.objects.exists()


# --- Ayuda y mapa (paso 5) ---


def test_la_ayuda_y_el_mapa_explican_los_agentes(cliente_admin):
    tema = cliente_admin.get('/ayuda/agentes-de-ia/').content.decode()
    assert 'Nunca elimina' in tema and 'revóquelo' in tema
    mapa = cliente_admin.get('/mapa/').content.decode()
    assert 'href="/config/agentes/"' in mapa and 'Una ubicación' in mapa
    busqueda = cliente_admin.get('/buscar/', {'q': 'token'}).content.decode()
    assert 'Agentes de IA' in busqueda
