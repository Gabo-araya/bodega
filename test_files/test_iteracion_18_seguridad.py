"""Iteración 18: los hallazgos de la revisión de seguridad (D-087)."""

import io
import json

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from PIL import Image

from agentes.api import LIMITE_POR_MINUTO, LIMITE_SIN_TOKEN_POR_MINUTO
from agentes.models import AccionAgente, Permiso, TokenAgente
from archivos.revision import ArchivoRechazado, revisar
from archivos.subidas import LimiteDeTamano
from compras.models import PorComprar
from inventario.models import Categoria, Componente

pytestmark = pytest.mark.django_db

ANOTAR = '/api/v1/por-comprar/anotar/'


def autorizacion(usuario, permiso=Permiso.LECTURA):
    _, secreto = TokenAgente.crear('t', permiso, usuario)
    return {'HTTP_AUTHORIZATION': f'Bearer {secreto}'}


@pytest.mark.parametrize('raro', ['\x00', '\ud800'])
def test_texto_que_la_base_no_acepta_queda_anotado(admin, raro):
    componente = Componente.objects.create(nombre='LED', categoria=Categoria.objects.first())
    cuerpo = json.dumps({'componente': componente.pk, 'cantidad': 1, f'x{raro}': f'y{raro}'})
    r = Client().post(
        ANOTAR,
        cuerpo,
        content_type='application/json',
        **autorizacion(admin, Permiso.ESCRITURA),
    )
    assert r.status_code == 201 and PorComprar.objects.count() == 1
    assert AccionAgente.objects.get().estado == 201


def test_nulo_en_la_consulta_no_salta_el_limite(admin):
    cabeceras, c = autorizacion(admin), Client()
    url = '/api/v1/etiquetas/?x%00=%00'
    for _ in range(LIMITE_POR_MINUTO):
        assert c.get(url, **cabeceras).status_code == 200
    assert c.get(url, **cabeceras).status_code == 429


def test_nulo_en_el_mensaje_de_error_queda_anotado(admin):
    r = Client().get('/api/v1/componentes/?etiqueta=a%00', **autorizacion(admin))
    assert r.status_code == 404 and AccionAgente.objects.get().estado == 404


def test_nombres_de_parametros_recortados(admin):
    cuerpo = json.dumps({'k' * 100_000: 'v'})
    Client().post(ANOTAR, cuerpo, content_type='application/json', **autorizacion(admin))
    assert len(json.dumps(AccionAgente.objects.get().parametros)) < 500


def test_sin_token_no_se_guarda_lo_enviado_y_hay_limite():
    c, cuerpo = Client(), json.dumps({'k' * 100_000: 'v'})
    for _ in range(LIMITE_SIN_TOKEN_POR_MINUTO):
        assert c.post(ANOTAR, cuerpo, content_type='application/json').status_code == 401
    for _ in range(5):
        assert c.post(ANOTAR, cuerpo, content_type='application/json').status_code == 429
    assert AccionAgente.objects.count() == LIMITE_SIN_TOKEN_POR_MINUTO
    assert all(a.parametros == {} for a in AccionAgente.objects.all())
    # El límite es por IP: otro equipo no queda afuera.
    otro = c.post(ANOTAR, cuerpo, content_type='application/json', REMOTE_ADDR='10.0.0.9')
    assert otro.status_code == 401


def test_subida_sin_sesion_no_se_guarda(monkeypatch):
    recibidos = []
    original = LimiteDeTamano.receive_data_chunk

    def espia(self, datos, inicio):
        recibidos.append(len(datos))
        return original(self, datos, inicio)

    monkeypatch.setattr(LimiteDeTamano, 'receive_data_chunk', espia)
    c = Client(enforce_csrf_checks=True)
    c.cookies['bodega_csrf'] = 'a' * 32  # Inventada: basta para que CSRF lea el formulario
    archivo = SimpleUploadedFile('a.bin', b'0' * 3_000_000)
    assert c.post('/inventario/nuevo/', {'f': archivo}).status_code == 403
    assert recibidos == []


@pytest.mark.parametrize('formato', ['GIF', 'BMP', 'TIFF'])
def test_otros_formatos_de_imagen_no_se_interpretan(formato):
    datos = io.BytesIO()
    Image.new('RGB', (4, 4)).save(datos, format=formato)
    with pytest.raises(ArchivoRechazado, match='no es una imagen válida'):
        revisar(datos, 'foto.png', len(datos.getvalue()), 10**6)


def test_tmp_con_tope():
    assert "tmpfs: ['/tmp:size=" in open('compose.yaml', encoding='utf-8').read()
