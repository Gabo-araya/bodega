"""Iteración 11, paso 1: navegación (D-052) y «publicable» al subir (D-058)."""

import io
import re

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from compras.models import EstadoPedido, Pedido, PorComprar, Tienda
from inventario.models import Categoria, Componente
from proyectos.models import EntradaBitacora, Proyecto

pytestmark = pytest.mark.django_db


def menu(html):
    """Los nombres del menú principal (la primera copia: la de pantallas anchas)."""
    nav = html.split('aria-label="Menú principal"')[1].split('</nav>')[0]
    return [n.strip() for n in re.findall(r'</i> ([^<]+)\s*</a>', nav)]


def test_menu_corto(cliente_admin):
    html = cliente_admin.get('/').content.decode()
    assert menu(html) == ['Inventario', 'Proyectos', 'Bitácora', 'Config']
    assert '<span class="visually-hidden">: inicio</span>' in html  # El logo lleva al inicio


@pytest.mark.parametrize(
    'ruta', ['/inventario/', '/por-comprar/', '/por-comprar/lista/', '/pedidos/']
)
def test_inventario_marcado_y_sus_pestanas(cliente_admin, ruta):
    html = cliente_admin.get(ruta).content.decode()
    actual = re.findall(r'<a class="nav-link active" href="([^"]+)"', html)
    assert actual[:2] == ['/inventario/'] * 2  # El menú, en sus dos copias
    assert 'aria-label="Secciones del inventario"' in html


def test_pestanas_cuentan_lo_pendiente(cliente_admin):
    c = Componente.objects.create(nombre='ESP32', categoria=Categoria.objects.first())
    PorComprar.objects.create(componente=c, cantidad=2)
    tienda = Tienda.objects.create(nombre='T')
    Pedido.objects.create(tienda=tienda, estado=EstadoPedido.EN_CAMINO)
    Pedido.objects.create(tienda=tienda, estado=EstadoPedido.RECIBIDO)
    html = cliente_admin.get('/inventario/').content.decode()
    assert '1<span class="visually-hidden"> anotado</span>' in html
    assert '1<span class="visually-hidden"> por recibir</span>' in html


def test_cabecera(cliente_admin):
    html = cliente_admin.get('/proyectos/').content.decode()
    assert 'role="search" method="get" action="/buscar/"' in html
    assert '<label class="visually-hidden" for="buscar-cabecera">Buscar en Bodega</label>' in html
    for url in ('/inventario/nuevo/', '/pedidos/nuevo/', '/proyectos/nuevo/'):
        assert f'<li><a href="{url}">' in html  # «+ Nuevo»
    assert '<span class="visually-hidden">Salir (admin)</span>' in html  # Solo el ícono
    assert 'data-tema-boton' not in html  # El tema está en Config


def test_config(cliente_admin):
    html = cliente_admin.get('/config/').content.decode()
    assert html.count('name="tema"') == 3 and 'data-tema-opciones hidden' in html
    assert 'Categorías' in html and 'Ordenar ubicaciones' in html and 'Tiendas' in html
    assert 'action="/descargar-base/"' in html and 'href="/admin/"' in html


def test_config_sin_admin_para_quien_no_es_staff(client, django_user_model):
    usuario = django_user_model.objects.create_user('otro', password='clave-de-prueba-larga')
    client.force_login(usuario)
    assert 'href="/admin/"' not in client.get('/config/').content.decode()


def test_config_exige_sesion(client):
    assert client.get('/config/').status_code == 302


def foto():
    datos = io.BytesIO()
    Image.new('RGB', (20, 10), 'red').save(datos, format='PNG')
    return SimpleUploadedFile('f.png', datos.getvalue())


def test_publicable_marcado_al_subir(cliente_admin):
    c = Componente.objects.create(nombre='ESP32', categoria=Categoria.objects.first())
    html = cliente_admin.get(f'/inventario/{c.pk}/adjuntos/nuevo/').content.decode()
    casilla = re.search(r'<input type="checkbox" name="publicable"[^>]*>', html).group(0)
    assert 'checked' in casilla


def test_foto_de_la_entrada_rapida_es_publicable(cliente_admin):
    p = Proyecto.objects.create(nombre='Riego')
    datos = {'tipo': 'avance', 'texto': 'Riego', 'archivo': foto(), 'texto_alternativo': 'Huerto'}
    cliente_admin.post(f'/proyectos/{p.pk}/bitacora/', datos)
    assert EntradaBitacora.objects.get().adjuntos.get().publicable
