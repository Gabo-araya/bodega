"""Iteración 3: lista "por comprar" y pedidos armados desde ella (D-019)."""

from datetime import date
from decimal import Decimal

import pytest

from compras.models import LineaPedido, Moneda, Pedido, PorComprar, Tienda
from core.filas import MAXIMO_FILAS
from inventario.models import Categoria, Componente

pytestmark = pytest.mark.django_db


@pytest.fixture
def componentes():
    esp32 = Categoria.objects.get(nombre='ESP32')
    return (
        Componente.objects.create(nombre='ESP32-C3', categoria=esp32),
        Componente.objects.create(nombre='BME280', categoria=esp32),
    )


@pytest.fixture
def lista(componentes):
    c3, bme = componentes
    return (
        PorComprar.objects.create(componente=c3, cantidad=5, nota='Para el riego'),
        PorComprar.objects.create(componente=bme, cantidad=2),
    )


@pytest.fixture
def compra_anterior(componentes):
    p = Pedido.objects.create(
        tienda=Tienda.objects.get(nombre='AliExpress'),
        fecha_compra=date(2026, 10, 1),
        moneda=Moneda.USD,
    )
    return LineaPedido.objects.create(
        pedido=p,
        componente=componentes[0],
        cantidad=3,
        precio_unitario=Decimal('2.35'),
        variante='Con pines soldados',
        url_producto='https://ejemplo.cl/c3',
    )


def test_en_el_menu(cliente_admin):
    html = cliente_admin.get('/por-comprar/').content.decode()
    assert 'href="/por-comprar/"' in html
    # En el menú (dos veces: ancho y celular, D-035), «Inventario» (D-052); además, las pestañas
    # «Por comprar» de Inventario (D-052) y «Anotados» (iteración 4).
    assert html.count('aria-current="page"') == 4
    assert 'aria-current="page">Anotados</a>' in html


def test_lista_exige_sesion(client):
    assert client.get('/por-comprar/').status_code == 302


def test_lista_vacia(cliente_admin):
    assert 'No hay nada por comprar' in cliente_admin.get('/por-comprar/').content.decode()


def test_lista(cliente_admin, lista, compra_anterior):
    html = cliente_admin.get('/por-comprar/').content.decode()
    assert 'Para el riego' in html
    assert f'name="por_comprar" value="{lista[0].pk}"' in html
    assert 'href="https://ejemplo.cl/c3"' in html  # Última compra
    assert 'US$\xa02,35' in html


def test_lista_en_consultas_acotadas(cliente_admin, lista, django_assert_max_num_queries):
    with django_assert_max_num_queries(8):
        cliente_admin.get('/por-comprar/')


def test_anotar_desde_la_ficha(cliente_admin, componentes):
    c3 = componentes[0]
    assert 'Anotar por comprar' in cliente_admin.get(c3.get_absolute_url()).content.decode()
    url = f'/por-comprar/anotar/{c3.pk}/'
    r = cliente_admin.post(url, {'cantidad': '4', 'nota': 'Barato en AliExpress'})
    assert r['Location'] == c3.get_absolute_url()
    assert PorComprar.objects.get().cantidad == 4
    assert 'Por comprar: 4' in cliente_admin.get(c3.get_absolute_url()).content.decode()
    # Anotarlo de nuevo cambia la misma fila: una por componente.
    cliente_admin.post(url, {'cantidad': '6'})
    assert PorComprar.objects.get().cantidad == 6


def test_cantidad_minima(cliente_admin, componentes):
    r = cliente_admin.post(f'/por-comprar/anotar/{componentes[0].pk}/', {'cantidad': '0'})
    assert r.status_code == 200
    assert not PorComprar.objects.exists()


def test_quitar_solo_por_post(cliente_admin, lista):
    url = f'/por-comprar/{lista[1].pk}/quitar/'
    assert cliente_admin.get(url).status_code == 405
    assert cliente_admin.post(url)['Location'] == '/por-comprar/'
    assert PorComprar.objects.count() == 1


def test_armar_pedido_propone_lineas(cliente_admin, lista, compra_anterior):
    url = f'/pedidos/nuevo/?por_comprar={lista[0].pk}&por_comprar={lista[1].pk}'
    html = cliente_admin.get(url).content.decode()
    assert 'Pedido armado desde «por comprar» con 2 componentes' in html
    assert f'<input type="hidden" name="por_comprar" value="{lista[0].pk}">' in html
    assert 'name="lineas-TOTAL_FORMS" value="3"' in html  # Las dos propuestas y una vacía
    assert 'name="lineas-0-cantidad" value="5"' in html
    assert 'name="lineas-0-precio_unitario" value="0"' not in html  # Vacío: hay que ponerlo
    assert 'value="https://ejemplo.cl/c3"' in html  # Enlace y variante de la última compra
    assert 'value="Con pines soldados"' in html


def test_armar_ignora_valores_invalidos(cliente_admin, lista):
    html = cliente_admin.get('/pedidos/nuevo/?por_comprar=x&por_comprar=999999').content.decode()
    assert 'Pedido armado' not in html


def test_guardar_saca_de_la_lista_solo_lo_pedido(cliente_admin, lista, componentes):
    c3, _ = componentes
    datos = {
        'tienda': Tienda.objects.get(nombre='AliExpress').pk,
        'fecha_compra': '2026-12-05',
        'estado': 'pedido',
        'moneda': 'USD',
        'envio': '0',
        'impuestos': '0',
        'por_comprar': [str(lista[0].pk), str(lista[1].pk)],
        'lineas-TOTAL_FORMS': '1',
        'lineas-INITIAL_FORMS': '0',
        'lineas-MIN_NUM_FORMS': '0',
        'lineas-MAX_NUM_FORMS': str(MAXIMO_FILAS),
        # Solo el ESP32-C3: el BME280 se dejó para otra tienda.
        'lineas-0-componente': str(c3.pk),
        'lineas-0-cantidad': '5',
        'lineas-0-precio_unitario': '2.10',
    }
    r = cliente_admin.post('/pedidos/nuevo/', datos, follow=True)
    assert 'Salieron de «por comprar»: 1.' in r.content.decode()
    assert list(PorComprar.objects.values_list('componente__nombre', flat=True)) == ['BME280']


def test_precio_olvidado_se_pide(cliente_admin, lista, componentes):
    datos = {
        'tienda': Tienda.objects.get(nombre='AliExpress').pk,
        'fecha_compra': '2026-12-05',
        'estado': 'pedido',
        'moneda': 'USD',
        'envio': '0',
        'impuestos': '0',
        'por_comprar': [str(lista[0].pk)],
        'lineas-TOTAL_FORMS': '1',
        'lineas-INITIAL_FORMS': '0',
        'lineas-MIN_NUM_FORMS': '0',
        'lineas-MAX_NUM_FORMS': str(MAXIMO_FILAS),
        'lineas-0-componente': str(componentes[0].pk),
        'lineas-0-cantidad': '5',
        'lineas-0-precio_unitario': '',
    }
    html = cliente_admin.post('/pedidos/nuevo/', datos).content.decode()
    assert 'id="id_lineas-0-precio_unitario_errores"' in html
    assert not Pedido.objects.exists()


def test_pedido_con_error_no_saca_nada(cliente_admin, lista, componentes):
    datos = {
        'tienda': '',  # Falta la tienda
        'fecha_compra': '2026-12-05',
        'estado': 'pedido',
        'moneda': 'USD',
        'envio': '0',
        'impuestos': '0',
        'por_comprar': [str(lista[0].pk)],
        'lineas-TOTAL_FORMS': '1',
        'lineas-INITIAL_FORMS': '0',
        'lineas-MIN_NUM_FORMS': '0',
        'lineas-MAX_NUM_FORMS': str(MAXIMO_FILAS),
        'lineas-0-componente': str(componentes[0].pk),
        'lineas-0-cantidad': '5',
        'lineas-0-precio_unitario': '2.10',
    }
    html = cliente_admin.post('/pedidos/nuevo/', datos).content.decode()
    assert PorComprar.objects.count() == 2
    assert f'<input type="hidden" name="por_comprar" value="{lista[0].pk}">' in html  # Se conserva
