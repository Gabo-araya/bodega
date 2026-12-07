"""Iteración 3: lista, ficha y formulario de pedidos (COM-2, COM-3, COM-9, D-020, D-021)."""

from datetime import date
from decimal import Decimal

import pytest

from compras.models import EstadoPedido, LineaPedido, Moneda, Pedido, Tienda
from compras.templatetags.compras import dinero
from core.filas import MAXIMO_FILAS
from inventario.models import Categoria, Componente, Ubicacion

pytestmark = pytest.mark.django_db

NUEVO = '/pedidos/nuevo/'


def gestion(total, iniciales=0):
    return {
        'lineas-TOTAL_FORMS': str(total),
        'lineas-INITIAL_FORMS': str(iniciales),
        'lineas-MIN_NUM_FORMS': '0',
        'lineas-MAX_NUM_FORMS': str(MAXIMO_FILAS),
    }


@pytest.fixture
def aliexpress():
    return Tienda.objects.get(nombre='AliExpress')


@pytest.fixture
def bme():
    return Componente.objects.create(
        nombre='BME280', modelo='GY-BME280', categoria=Categoria.objects.get(nombre='ESP32')
    )


@pytest.fixture
def pedido(aliexpress, bme):
    p = Pedido.objects.create(
        tienda=aliexpress,
        vendedor='Tienda XYZ',
        numero_orden='8123456789',
        fecha_compra=date(2026, 11, 20),
        moneda=Moneda.USD,
        envio=Decimal('1.50'),
        total_clp=4790,
    )
    LineaPedido.objects.create(
        pedido=p,
        componente=bme,
        cantidad=2,
        precio_unitario=Decimal('1.60'),
        variante='3,3 V',
        url_producto='https://ejemplo.cl/bme',
    )
    return p


def datos_nuevo(tienda, componente, **extra):
    return {
        'tienda': tienda.pk,
        'fecha_compra': '2026-12-01',
        'estado': 'pedido',
        'moneda': 'USD',
        'envio': '0.99',
        'impuestos': '0',
        'total_clp': '3500',
        **gestion(1),
        'lineas-0-componente': componente.pk,
        'lineas-0-cantidad': '5',
        'lineas-0-precio_unitario': '0.45',
        'lineas-0-url_producto': 'es.aliexpress.com/item/1.html',
        **extra,
    }


# --- Rutas, menú y montos ---


def test_rutas_del_pedido(pedido):
    assert pedido.get_absolute_url() == f'/pedidos/{pedido.pk}/'
    assert pedido.migas()[0] == ('Pedidos', '/pedidos/')


def test_pedidos_ya_no_es_provisional(cliente_admin):
    html = cliente_admin.get('/pedidos/').content.decode()
    assert 'Llega en la iteración' not in html
    assert 'aria-current="page"' in html and 'Agregar pedido' in html


@pytest.mark.parametrize(
    'valor,moneda,texto',
    [
        (Decimal('6700'), 'CLP', '$\xa06.700'),
        (4790, 'CLP', '$\xa04.790'),
        (Decimal('6.70'), 'USD', 'US$\xa06,70'),
        (Decimal('1'), 'USD', 'US$\xa01,00'),  # Dólares siempre con centavos
        (Decimal('2990.50'), 'CLP', '$\xa02.990,50'),
        (Decimal('1234.5'), 'USD', 'US$\xa01.234,50'),
        (None, 'USD', ''),
    ],
)
def test_formato_de_montos(valor, moneda, texto):
    assert dinero(valor, moneda) == texto


# --- Lista ---


def test_lista_exige_sesion(client):
    assert client.get('/pedidos/').status_code == 302


def test_lista_muestra_totales(cliente_admin, pedido):
    html = cliente_admin.get('/pedidos/').content.decode()
    assert 'AliExpress del 20 de noviembre de 2026' in html
    assert 'US$\xa04,70' in html  # 2 × 1,60 + 1,50 de envío
    assert '$\xa04.790' in html
    assert '1 pedido' in html


def test_lista_vacia(cliente_admin):
    assert 'Todavía no hay pedidos' in cliente_admin.get('/pedidos/').content.decode()


@pytest.mark.parametrize(
    'filtro,encuentra',
    [
        ('q=8123', True),
        ('q=xyz', True),
        ('q=bme', True),  # Por componente
        ('q=nada', False),
        ('estado=pendientes', True),
        ('estado=recibido', False),
        ('tienda=999', False),  # Inválido: se ignora... salvo que no exista ninguno
    ],
)
def test_filtros(cliente_admin, pedido, filtro, encuentra):
    html = cliente_admin.get(f'/pedidos/?{filtro}').content.decode()
    if filtro == 'tienda=999':
        assert 'AliExpress del 20' in html  # Valor inválido: el filtro se ignora
    else:
        assert ('AliExpress del 20' in html) == encuentra


def test_buscar_por_componente_no_duplica(cliente_admin, pedido, bme):
    LineaPedido.objects.create(pedido=pedido, componente=bme, cantidad=1)
    html = cliente_admin.get('/pedidos/?q=bme').content.decode()
    # Una sola fila (iteración 13: el nombre también va en «Editar …» de su fila).
    assert html.count('>AliExpress del 20 de noviembre') == 1
    assert 'US$\xa04,70' in html  # La segunda línea no tiene precio: el total no se duplica


def test_lista_htmx_devuelve_fragmento(cliente_admin, pedido):
    r = cliente_admin.get('/pedidos/?q=8123', headers={'HX-Request': 'true'})
    html = r.content.decode()
    assert '<html' not in html
    assert 'hx-swap-oob="innerHTML:#total-resultados"' in html


def test_lista_en_consultas_acotadas(cliente_admin, pedido, django_assert_max_num_queries):
    for _ in range(30):
        Pedido.objects.create(tienda=pedido.tienda)
    with django_assert_max_num_queries(10):
        cliente_admin.get('/pedidos/')


# --- Ficha ---


def test_ficha(cliente_admin, pedido, bme):
    html = cliente_admin.get(pedido.get_absolute_url()).content.decode()
    assert 'Tienda XYZ' in html and '8123456789' in html
    assert f'href="/inventario/{bme.pk}/"' in html
    assert 'href="https://ejemplo.cl/bme" target="_blank" rel="noopener noreferrer"' in html
    assert 'US$\xa03,20' in html  # Subtotal de la línea
    assert 'US$\xa04,70' in html  # Total
    assert 'Llegaron' not in html  # Todavía no se recibe


def test_ficha_inexistente(cliente_admin):
    assert cliente_admin.get('/pedidos/999999/').status_code == 404


# --- Formulario ---


def test_formulario_nuevo(cliente_admin, bme):
    html = cliente_admin.get(NUEVO).content.decode()
    assert 'BME280 (GY-BME280)' in html
    assert 'type="date"' in html
    assert '<option value="recibido"' not in html  # D-021


def test_crear_pedido(cliente_admin, aliexpress, bme):
    r = cliente_admin.post(NUEVO, datos_nuevo(aliexpress, bme))
    p = Pedido.objects.get()
    assert r['Location'] == p.get_absolute_url()
    linea = p.lineas.get()
    assert (linea.cantidad, linea.precio_unitario) == (5, Decimal('0.45'))
    assert linea.url_producto == 'https://es.aliexpress.com/item/1.html'
    assert p.total() == Decimal('3.24')
    assert p.total_clp == 3500


def test_guardar_y_seguir(cliente_admin, aliexpress, bme):
    r = cliente_admin.post(NUEVO, datos_nuevo(aliexpress, bme, seguir='1'))
    assert r['Location'] == f'/pedidos/{Pedido.objects.get().pk}/editar/'


def test_no_se_marca_recibido_a_mano(cliente_admin, aliexpress, bme):
    r = cliente_admin.post(NUEVO, datos_nuevo(aliexpress, bme, estado='recibido'))
    assert r.status_code == 200
    assert 'href="#id_estado"' in r.content.decode()
    assert not Pedido.objects.exists()


def test_error_en_una_linea_no_guarda_nada(cliente_admin, aliexpress, bme):
    datos = datos_nuevo(aliexpress, bme, **{'lineas-0-cantidad': '0'})
    html = cliente_admin.post(NUEVO, datos).content.decode()
    assert 'href="#lineas"' in html
    assert not Pedido.objects.exists()


def test_montos_negativos_rechazados(cliente_admin, aliexpress, bme):
    cliente_admin.post(NUEVO, datos_nuevo(aliexpress, bme, envio='-1'))
    assert not Pedido.objects.exists()


def test_componente_desactivado_no_se_ofrece(cliente_admin, bme):
    bme.activo = False
    bme.save()
    assert 'BME280' not in cliente_admin.get(NUEVO).content.decode()


def test_editar_cambia_lineas(cliente_admin, pedido):
    linea = pedido.lineas.get()
    datos = {
        'tienda': pedido.tienda.pk,
        'fecha_compra': '2026-11-20',
        'estado': 'en_camino',
        'moneda': 'USD',
        'envio': '1.50',
        'impuestos': '0',
        **gestion(1, 1),
        'lineas-0-id': linea.pk,
        'lineas-0-componente': linea.componente.pk,
        'lineas-0-cantidad': '4',
        'lineas-0-precio_unitario': '1.60',
    }
    assert cliente_admin.post(f'/pedidos/{pedido.pk}/editar/', datos).status_code == 302
    pedido.refresh_from_db()
    assert pedido.estado == EstadoPedido.EN_CAMINO
    assert pedido.lineas.get().cantidad == 4


def test_pedido_recibido_no_cambia_lineas_ni_estado(cliente_admin, pedido):
    Pedido.objects.filter(pk=pedido.pk).update(estado=EstadoPedido.RECIBIDO)
    url = f'/pedidos/{pedido.pk}/editar/'
    html = cliente_admin.get(url).content.decode()
    assert 'name="lineas-TOTAL_FORMS"' not in html
    assert 'sus líneas no cambian' in html
    datos = {
        'tienda': pedido.tienda.pk,
        'fecha_compra': '2026-11-20',
        'estado': 'pedido',  # Intento de volver atrás: se ignora (campo deshabilitado)
        'moneda': 'USD',
        'envio': '1.50',
        'impuestos': '0',
        'nota': 'Llegó en una bolsa',
    }
    assert cliente_admin.post(url, datos).status_code == 302
    pedido.refresh_from_db()
    assert (pedido.estado, pedido.nota) == (EstadoPedido.RECIBIDO, 'Llegó en una bolsa')


def test_formulario_en_consultas_acotadas(cliente_admin, pedido, django_assert_max_num_queries):
    Ubicacion.objects.create(nombre='Caja')
    with django_assert_max_num_queries(15):
        cliente_admin.get(f'/pedidos/{pedido.pk}/editar/')
