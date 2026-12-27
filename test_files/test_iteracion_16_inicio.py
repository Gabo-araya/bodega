"""R6, D-081: el inicio muestra los números del taller, cada uno con el enlace a su lista."""

import pytest

from compras.models import EstadoPedido, Pedido, PorComprar, Tienda
from core.inicio import resumen
from inventario.models import Categoria, Componente, Existencia, Ubicacion
from proyectos.models import EstadoProyecto, Proyecto

pytestmark = pytest.mark.django_db


@pytest.fixture
def taller():
    categoria = Categoria.objects.first()
    caja = Ubicacion.objects.create(nombre='Caja')
    led = Componente.objects.create(nombre='LED', categoria=categoria, cantidad_minima=2000)
    esp = Componente.objects.create(nombre='ESP32', categoria=categoria)
    viejo = Componente.objects.create(nombre='Viejo', categoria=categoria, activo=False)
    Existencia.objects.create(componente=led, ubicacion=caja, cantidad=1200)
    Existencia.objects.create(componente=esp, ubicacion=caja, cantidad=3)
    Existencia.objects.create(componente=viejo, ubicacion=caja, cantidad=50)  # No cuenta
    PorComprar.objects.create(componente=esp, cantidad=2)
    tienda = Tienda.objects.create(nombre='T')
    Pedido.objects.create(tienda=tienda, estado=EstadoPedido.EN_CAMINO)
    Pedido.objects.create(tienda=tienda, estado=EstadoPedido.RECIBIDO)  # No cuenta
    Proyecto.objects.create(nombre='Riego', estado=EstadoProyecto.EN_CURSO)
    Proyecto.objects.create(nombre='Idea', estado=EstadoProyecto.IDEA)  # No cuenta


def test_cifras(taller):
    assert resumen()['cifras'] == {
        'componentes': 2,
        'unidades': 1203,
        'por_comprar': 2,  # D-085: el ESP32 anotado y el LED bajo su mínimo
        'por_recibir': 1,
        'en_curso': 1,
        'bajo_minimo': 1,  # ESP32 no tiene mínimo
    }


def test_cifras_sin_nada():
    assert set(resumen()['cifras'].values()) == {0}


def test_numeros_con_enlace(cliente_admin, taller):
    html = cliente_admin.get('/').content.decode()
    assert 'aria-labelledby="titulo-cifras"' in html
    assert '<span class="cifra-numero">2</span> componentes' in html
    assert '1.203 unidades' in html  # Separador de miles chileno
    assert 'href="/por-comprar/lista/"><span class="cifra-numero">2</span> por comprar' in html
    assert '?estado=pendientes"><span class="cifra-numero">1</span> pedido por recibir' in html
    assert '?estado=en_curso"><span class="cifra-numero">1</span> proyecto en curso' in html
    assert '?stock=pocos"><span class="cifra-numero">1</span> bajo su mínimo' in html
