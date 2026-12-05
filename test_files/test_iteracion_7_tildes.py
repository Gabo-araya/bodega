"""Iteración 7, paso 2: buscar sin importar tildes ni mayúsculas (D-033)."""

import pytest

from compras.models import LineaPedido, Pedido, Tienda
from inventario.models import Categoria, Componente
from proyectos.models import EntradaBitacora, Proyecto

pytestmark = pytest.mark.django_db


@pytest.fixture
def datos():
    rele = Componente.objects.create(
        nombre='Módulo relé', fabricante='Songle', categoria=Categoria.objects.first()
    )
    Componente.objects.create(nombre='Zumbador XQ7', categoria=Categoria.objects.first())
    riego = Proyecto.objects.create(nombre='Riego', descripcion='Abre una válvula')
    EntradaBitacora.objects.create(proyecto=riego, texto='x', causa='Caída de tensión')
    pedido = Pedido.objects.create(tienda=Tienda.objects.create(nombre='T'), nota='Envío rápido')
    LineaPedido.objects.create(pedido=pedido, componente=rele, cantidad=1, precio_unitario=1)
    return rele


@pytest.mark.parametrize(
    'url, busqueda, esperado',
    [
        ('/inventario/', 'modulo rele', 'Módulo relé'),
        ('/inventario/', 'MÓDULO', 'Módulo relé'),
        ('/inventario/', 'songle', 'Módulo relé'),
        ('/proyectos/', 'valvula', 'Riego'),
        ('/bitacora/', 'caida', 'Caída de tensión'),
        ('/pedidos/', 'envio', 'Envío rápido'),
        ('/pedidos/', 'rele', 'Envío rápido'),  # Por el componente de una línea
    ],
)
def test_sin_tildes(cliente_admin, datos, url, busqueda, esperado):
    html = cliente_admin.get(url, {'q': busqueda}).content.decode()
    assert 'Ningún' not in html and 'Ninguna' not in html, (url, busqueda)
    if url == '/inventario/':
        assert 'Zumbador XQ7' not in html  # Sigue filtrando


def test_con_tildes_tambien(cliente_admin, datos):
    html = cliente_admin.get('/inventario/', {'q': 'relé'}).content.decode()
    assert 'Módulo relé' in html and 'Zumbador XQ7' not in html
