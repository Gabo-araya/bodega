"""Iteración 12, paso 3: la pestaña Ubicaciones del inventario, con sus fotos (D-063)."""

import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from archivos.servicios import crear_adjunto
from inventario.models import Categoria, Componente, Existencia, Ubicacion

pytestmark = pytest.mark.django_db
URL = '/inventario/ubicaciones/'


def png():
    datos = io.BytesIO()
    Image.new('RGB', (20, 10), 'blue').save(datos, format='PNG')
    return SimpleUploadedFile('f.png', datos.getvalue())


@pytest.fixture
def cajas():
    estante = Ubicacion.objects.create(nombre='Estante')
    caja = Ubicacion.objects.create(nombre='Caja', padre=estante, descripcion='Azul')
    return estante, caja


@pytest.mark.parametrize('url', ['/inventario/', URL, '/pedidos/', '/por-comprar/'])
def test_la_pestana_en_todo_el_inventario(cliente_admin, url):
    html = cliente_admin.get(url).content.decode()
    assert f'href="{URL}"' in html and 'Ubicaciones</a>' in html


def test_pestana_actual(cliente_admin):
    html = cliente_admin.get(URL).content.decode()
    assert f'<a class="nav-link active" href="{URL}" aria-current="page">' in html
    assert '<a class="nav-link active" href="/inventario/"' in html  # El menú: Inventario


def test_lista_en_orden_de_arbol_con_foto(cliente_admin, cajas):
    estante, caja = cajas
    c = Componente.objects.create(nombre='ESP32', categoria=Categoria.objects.first())
    Existencia.objects.create(componente=c, ubicacion=caja, cantidad=1)
    foto = crear_adjunto(png(), ubicacion=caja, titulo='Caja', texto_alternativo='x')
    html = cliente_admin.get(URL).content.decode()
    plano = ''.join(html.split())
    # Iteración 13: el nombre es el enlace a lo que hay ahí.
    assert plano.index('>Estante<span') < plano.index('>Estante›Caja<span')
    assert (
        f'<a class="flex-shrink-0" href="/archivos/{foto.pk}/" data-visor="Estante › Caja" '
        'data-visor-alt="Foto de Caja"><img class="miniatura-lista' in html
    )
    assert 'alt="Ver la foto de Caja"' in html and 'Azul' in html
    assert '2 ubicaciones' in html
    assert f'href="/inventario/?ubicacion={caja.pk}"' in html
    # Sin foto: ofrece agregarla.
    assert f'href="/inventario/ubicaciones/{estante.pk}/adjuntos/nuevo/"' in html
    assert f'href="/inventario/ubicaciones/{caja.pk}/adjuntos/nuevo/"' not in html


def test_sin_ubicaciones(cliente_admin):
    assert 'Todavía no hay ubicaciones' in cliente_admin.get(URL).content.decode()


def test_filtros(cliente_admin, cajas):
    estante, caja = cajas
    otra = Ubicacion.objects.create(nombre='Repisa')
    html = cliente_admin.get(URL, {'q': 'azul'}).content.decode()  # En la descripción
    assert '1 ubicación' in html and 'Estante › Caja' in html and 'Repisa</span>' not in html
    html = cliente_admin.get(URL, {'dentro': estante.pk}).content.decode()
    assert '2 ubicaciones' in html and 'Repisa</span>' not in html
    html = cliente_admin.get(URL, {'q': 'nada'}).content.decode()
    assert 'Ninguna ubicación coincide' in html
    # Con HTMX, solo los resultados y el total fuera de banda.
    parcial = cliente_admin.get(URL, {'q': 'repi'}, HTTP_HX_REQUEST='true').content.decode()
    assert '<html' not in parcial and 'hx-swap-oob' in parcial
    assert f'/inventario/ubicaciones/{otra.pk}/' in parcial


def test_consultas(cliente_admin, cajas, django_assert_max_num_queries):
    for i in range(5):
        u = Ubicacion.objects.create(nombre=f'Cajón {i}', padre=cajas[1])
        crear_adjunto(png(), ubicacion=u, titulo='Foto', texto_alternativo='x')
    # Sesión, usuario, las dos de las pestañas, el árbol para el filtro, el árbol y los datos de
    # todas: no una por fila. Iteración 13 (D-071): +2, los padres y las existencias para sumar
    # con lo de adentro.
    with django_assert_max_num_queries(10):
        cliente_admin.get(URL)


def test_exige_sesion(client):
    assert client.get(URL).status_code == 302
