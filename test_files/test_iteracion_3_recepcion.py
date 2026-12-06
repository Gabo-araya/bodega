"""Iteración 3: recibir pedidos (COM-4, D-021), compras en la ficha (COM-5) y adjuntos (COM-7)."""

from datetime import date
from decimal import Decimal

import pytest
from auditlog.models import LogEntry
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile

from archivos.models import Adjunto
from archivos.servicios import crear_adjunto
from compras.models import EstadoPedido, LineaPedido, Moneda, Pedido, Tienda
from compras.servicios import NoSePuedeRecibir, Recepcion, recibir
from inventario.models import Categoria, Componente, EstadoExistencia, Existencia, Ubicacion

pytestmark = pytest.mark.django_db


@pytest.fixture
def cajas():
    estante = Ubicacion.objects.create(nombre='Estante A')
    return (
        Ubicacion.objects.create(nombre='Caja 1', padre=estante),
        Ubicacion.objects.create(nombre='Caja 2', padre=estante),
    )


@pytest.fixture
def componentes():
    esp32 = Categoria.objects.get(nombre='ESP32')
    return (
        Componente.objects.create(nombre='ESP32-C3', categoria=esp32),
        Componente.objects.create(nombre='BME280', categoria=esp32),
    )


@pytest.fixture
def pedido(componentes):
    p = Pedido.objects.create(
        tienda=Tienda.objects.get(nombre='AliExpress'),
        fecha_compra=date(2026, 11, 2),
        moneda=Moneda.USD,
    )
    for c, n in zip(componentes, (3, 2), strict=True):
        LineaPedido.objects.create(
            pedido=p,
            componente=c,
            cantidad=n,
            precio_unitario=Decimal('2.35'),
            url_producto=f'https://ejemplo.cl/{c.pk}',
        )
    return p


def datos_recepcion(pedido, cantidades, ubicaciones, fecha='2026-11-20'):
    datos = {'fecha': fecha}
    for linea, n, u in zip(pedido.lineas.order_by('pk'), cantidades, ubicaciones, strict=True):
        datos[f'linea-{linea.pk}-cantidad'] = str(n)
        datos[f'linea-{linea.pk}-ubicacion'] = str(u.pk) if u else ''
    return datos


def disponible(componente):
    return Componente.objects.con_cantidades().get(pk=componente.pk).disponible


# --- Servicio ---


def test_recibir_suma_y_deja_recibido(pedido, componentes, cajas):
    c3, bme = componentes
    Existencia.objects.create(componente=c3, ubicacion=cajas[0], cantidad=1)
    lineas = list(pedido.lineas.order_by('pk'))
    sumadas = recibir(
        pedido,
        date(2026, 11, 20),
        [Recepcion(lineas[0], 3, cajas[0]), Recepcion(lineas[1], 1, cajas[1])],
    )
    assert sumadas == 4
    assert disponible(c3) == 4  # 1 que había + 3 (misma fila de existencia)
    assert Existencia.objects.filter(componente=c3).count() == 1
    e = Existencia.objects.get(componente=bme)
    assert (e.ubicacion, e.estado, e.cantidad) == (cajas[1], EstadoExistencia.NUEVO, 1)
    pedido.refresh_from_db()
    assert (pedido.estado, pedido.fecha_recepcion) == (EstadoPedido.RECIBIDO, date(2026, 11, 20))
    lineas[1].refresh_from_db()
    assert (lineas[1].cantidad_recibida, lineas[1].ubicacion_recibida) == (1, cajas[1])


def test_recibir_dos_veces_no_suma_dos_veces(pedido, componentes, cajas):
    lineas = list(pedido.lineas.order_by('pk'))
    recepciones = [Recepcion(lineas[0], 3, cajas[0]), Recepcion(lineas[1], 2, cajas[0])]
    recibir(pedido, date(2026, 11, 20), recepciones)
    copia_vieja = Pedido.objects.get(pk=pedido.pk)
    copia_vieja.estado = EstadoPedido.PEDIDO  # Como la tenía otra pestaña antes de recibir
    with pytest.raises(NoSePuedeRecibir):
        recibir(copia_vieja, date(2026, 11, 20), recepciones)
    assert disponible(componentes[0]) == 3


def test_lo_que_no_llego_no_suma(pedido, componentes, cajas):
    lineas = list(pedido.lineas.order_by('pk'))
    recibir(
        pedido, date.today(), [Recepcion(lineas[0], 0, None), Recepcion(lineas[1], 2, cajas[0])]
    )
    assert not Existencia.objects.filter(componente=componentes[0]).exists()
    lineas[0].refresh_from_db()
    assert (lineas[0].cantidad_recibida, lineas[0].ubicacion_recibida) == (0, None)


def test_pedido_cancelado_no_se_recibe(pedido, componentes, cajas):
    Pedido.objects.filter(pk=pedido.pk).update(estado=EstadoPedido.CANCELADO)
    pedido.refresh_from_db()
    with pytest.raises(NoSePuedeRecibir):
        recibir(pedido, date.today(), [])


def test_recepcion_queda_auditada(pedido, componentes, cajas):
    lineas = list(pedido.lineas.order_by('pk'))
    recibir(
        pedido, date.today(), [Recepcion(lineas[0], 3, cajas[0]), Recepcion(lineas[1], 0, None)]
    )
    e = Existencia.objects.get(componente=componentes[0])
    assert LogEntry.objects.get_for_object(e).exists()


# --- Pantalla ---


def test_recibir_exige_sesion(client, pedido):
    assert client.get(f'/pedidos/{pedido.pk}/recibir/').status_code == 302


def test_propone_todo_y_donde_ya_hay(cliente_admin, pedido, componentes, cajas):
    # Las dañadas, aunque sean más, no atraen a las nuevas: se propone donde están las buenas.
    Existencia.objects.create(
        componente=componentes[1], ubicacion=cajas[0], cantidad=9, estado=EstadoExistencia.DANADO
    )
    Existencia.objects.create(componente=componentes[1], ubicacion=cajas[1], cantidad=5)
    linea_bme = pedido.lineas.get(componente=componentes[1])
    html = cliente_admin.get(f'/pedidos/{pedido.pk}/recibir/').content.decode()
    assert f'name="linea-{linea_bme.pk}-cantidad" value="2"' in html
    assert f'<option value="{cajas[1].pk}" selected>Estante A › Caja 2</option>' in html


def test_recibir_por_la_pantalla(cliente_admin, pedido, componentes, cajas):
    url = f'/pedidos/{pedido.pk}/recibir/'
    r = cliente_admin.post(url, datos_recepcion(pedido, (3, 1), cajas), follow=True)
    assert 'Se recibió el pedido. Al inventario: 4 unidades.' in r.content.decode()
    assert 'Llegaron 3, guardadas en Estante A › Caja 1.' in r.content.decode()
    assert disponible(componentes[0]) == 3
    # Ya recibido: la pantalla de recepción solo lo dice.
    r = cliente_admin.get(url, follow=True)
    assert 'El pedido ya está «recibido»' in r.content.decode()


def test_cantidad_sin_ubicacion(cliente_admin, pedido, componentes, cajas):
    datos = datos_recepcion(pedido, (3, 2), (cajas[0], None))
    html = cliente_admin.post(f'/pedidos/{pedido.pk}/recibir/', datos).content.decode()
    linea = pedido.lineas.get(componente=componentes[1])
    assert 'Indique dónde se guardan.' in html
    assert f'href="#linea-{linea.pk}"' in html  # El resumen lleva a la línea
    assert not Existencia.objects.exists()  # Todo o nada


def test_no_llegan_mas_de_las_pedidas(cliente_admin, pedido, cajas):
    datos = datos_recepcion(pedido, (4, 2), cajas)
    cliente_admin.post(f'/pedidos/{pedido.pk}/recibir/', datos)
    assert not Existencia.objects.exists()


def test_pedido_sin_lineas_no_se_recibe(cliente_admin):
    p = Pedido.objects.create(tienda=Tienda.objects.get(nombre='Amazon'))
    r = cliente_admin.get(f'/pedidos/{p.pk}/recibir/')
    assert r['Location'] == f'/pedidos/{p.pk}/editar/'


def test_boton_recibir_solo_si_corresponde(cliente_admin, pedido, cajas):
    url = pedido.get_absolute_url()
    assert 'Recibir pedido' in cliente_admin.get(url).content.decode()
    Pedido.objects.filter(pk=pedido.pk).update(estado=EstadoPedido.CANCELADO)
    assert 'Recibir pedido' not in cliente_admin.get(url).content.decode()


def test_sin_ubicaciones_lo_avisa(cliente_admin, pedido):
    html = cliente_admin.get(f'/pedidos/{pedido.pk}/recibir/').content.decode()
    assert 'Todavía no hay ubicaciones' in html


# --- Compras en la ficha del componente (COM-5) ---


def test_ficha_del_componente_muestra_sus_compras(cliente_admin, pedido, componentes):
    c3 = componentes[0]
    html = cliente_admin.get(c3.get_absolute_url()).content.decode()
    assert f'href="/pedidos/{pedido.pk}/">AliExpress del 2 de noviembre de 2026</a>' in html
    assert 'US$\xa02,35' in html
    assert f'href="https://ejemplo.cl/{c3.pk}" target="_blank" rel="noopener noreferrer"' in html


def test_ficha_sin_compras(cliente_admin, componentes):
    html = cliente_admin.get(componentes[0].get_absolute_url()).content.decode()
    assert 'Sin compras registradas' in html


def test_ficha_con_compras_en_consultas_acotadas(
    cliente_admin, pedido, componentes, django_assert_max_num_queries
):
    for _ in range(10):
        LineaPedido.objects.create(pedido=pedido, componente=componentes[0], cantidad=1)
    # Iteración 9: más las fotos de la bitácora (DOC-7) y los equivalentes (CAT-8).
    with django_assert_max_num_queries(14):
        cliente_admin.get(componentes[0].get_absolute_url())


# --- Adjuntos en pedidos (COM-7) ---


def test_adjunto_de_pedido(cliente_admin, pedido):
    url = f'/pedidos/{pedido.pk}/adjuntos/nuevo/'
    r = cliente_admin.post(
        url,
        {
            'archivo': SimpleUploadedFile('boleta.pdf', b'%PDF-1.4'),
            'titulo': 'Comprobante',
            'tipo': 'comprobante',
        },
    )
    a = Adjunto.objects.get()
    assert (a.pedido, a.componente, a.dueno) == (pedido, None, pedido)
    assert r['Location'] == f'/pedidos/{pedido.pk}/#adjuntos'
    html = cliente_admin.get(pedido.get_absolute_url()).content.decode()
    assert f'href="/archivos/{a.pk}/">Comprobante</a>' in html
    # Editar y quitar vuelven al pedido.
    assert cliente_admin.post(f'/archivos/{a.pk}/quitar/')['Location'] == r['Location']


def test_adjunto_con_dos_duenos_rechazado(pedido, componentes):
    with pytest.raises(ValidationError):
        crear_adjunto(
            SimpleUploadedFile('m.pdf', b'%PDF-1.4'),
            componente=componentes[0],
            pedido=pedido,
            titulo='Doble',
        )
