"""Iteración 4, paso 5: cantidad mínima (INV-7) y lista de compras calculada (FAC-6, D-024,
D-026)."""

import csv
import io
from datetime import date
from decimal import Decimal

import pytest

from compras.models import LineaPedido, Moneda, Pedido, PorComprar, Tienda
from inventario.models import Categoria, Componente, Existencia, Ubicacion
from proyectos.exportar import celda_segura, csv_para_excel
from proyectos.models import EstadoProyecto, Material, Proyecto, Situacion
from proyectos.servicios import lista_de_compras

pytestmark = pytest.mark.django_db


@pytest.fixture
def caja():
    return Ubicacion.objects.create(nombre='Caja 1')


def componente(nombre, hay=0, minimo=None, caja=None):
    c = Componente.objects.create(
        nombre=nombre, categoria=Categoria.objects.get(nombre='ESP32'), cantidad_minima=minimo
    )
    if hay:
        Existencia.objects.create(componente=c, ubicacion=caja, cantidad=hay)
    return c


def comprar():
    return {f.componente.nombre: f.comprar for f in lista_de_compras()}


# --- Cantidad mínima (INV-7) ---


def test_quedan_pocos(cliente_admin, caja):
    c = componente('ESP32-C3', hay=2, minimo=5, caja=caja)
    componente('Con de sobra', hay=9, minimo=5, caja=caja)
    componente('Sin mínimo', hay=1, caja=caja)
    html = cliente_admin.get(c.get_absolute_url()).content.decode()
    assert 'Quedan pocos' in html and 'mínimo 5' in html
    html = cliente_admin.get('/inventario/?stock=pocos').content.decode()
    assert 'ESP32-C3' in html and 'Con de sobra' not in html and 'Sin mínimo' not in html


def test_minimo_en_el_formulario(cliente_admin):
    assert 'name="cantidad_minima"' in cliente_admin.get('/inventario/nuevo/').content.decode()


# --- Cálculo (D-026) ---


def test_proyectos_minimo_y_anotado(caja):
    riego = Proyecto.objects.create(nombre='Riego', estado=EstadoProyecto.EN_CURSO)
    estacion = Proyecto.objects.create(nombre='Estación')  # Idea
    c3 = componente('ESP32-C3', hay=1, caja=caja)
    Material.objects.create(proyecto=riego, componente=c3, cantidad=2)
    Material.objects.create(proyecto=estacion, componente=c3, cantidad=1)
    bme = componente('BME280', hay=1, minimo=3, caja=caja)
    rele = componente('Relé', caja=caja)
    PorComprar.objects.create(componente=rele, cantidad=4)
    assert comprar() == {'BME280': 2, 'ESP32-C3': 2, 'Relé': 4}
    fila = next(f for f in lista_de_compras() if f.componente == c3)
    assert [(p.nombre, n) for p, n in fila.proyectos] == [('Estación', 1), ('Riego', 2)]
    assert bme  # Bajo su mínimo: 3 − 1


def test_anotado_no_se_suma_a_lo_calculado(caja):
    riego = Proyecto.objects.create(nombre='Riego')
    c3 = componente('ESP32-C3', caja=caja)
    Material.objects.create(proyecto=riego, componente=c3, cantidad=3)
    PorComprar.objects.create(componente=c3, cantidad=2)
    assert comprar() == {'ESP32-C3': 3}  # El mayor, no 5
    PorComprar.objects.filter(componente=c3).update(cantidad=10)
    assert comprar() == {'ESP32-C3': 10}


def test_lo_que_no_cuenta(caja):
    c3 = componente('ESP32-C3', hay=2, caja=caja)
    for estado in (EstadoProyecto.EN_PAUSA, EstadoProyecto.FUNCIONANDO, EstadoProyecto.ABANDONADO):
        p = Proyecto.objects.create(nombre=estado, estado=estado)
        Material.objects.create(proyecto=p, componente=c3, cantidad=5)
    riego = Proyecto.objects.create(nombre='Riego')
    # Asignado ya está reservado; instalado ya está en el proyecto.
    Material.objects.create(proyecto=riego, componente=c3, cantidad=2, situacion=Situacion.ASIGNADO)
    Material.objects.create(
        proyecto=riego, componente=c3, cantidad=9, situacion=Situacion.INSTALADO
    )
    assert comprar() == {}


def test_minimo_y_proyecto_se_suman(caja):
    """Para el proyecto y para que después queden las del mínimo."""
    c3 = componente('ESP32-C3', hay=3, minimo=2, caja=caja)
    Material.objects.create(
        proyecto=Proyecto.objects.create(nombre='Riego'), componente=c3, cantidad=2
    )
    assert comprar() == {'ESP32-C3': 1}


# --- Pantalla y CSV ---


@pytest.fixture
def con_lista(caja):
    riego = Proyecto.objects.create(nombre='Riego')
    c3 = componente('=HYPERLINK("http://malo")', caja=caja)
    Material.objects.create(proyecto=riego, componente=c3, cantidad=2)
    pedido = Pedido.objects.create(
        tienda=Tienda.objects.get(nombre='AliExpress'),
        fecha_compra=date(2026, 11, 1),
        moneda=Moneda.USD,
    )
    LineaPedido.objects.create(
        pedido=pedido,
        componente=c3,
        cantidad=1,
        precio_unitario=Decimal('2.35'),
        url_producto='https://ejemplo.cl/c3',
    )
    return c3


def test_pantalla(cliente_admin, con_lista):
    html = cliente_admin.get('/por-comprar/lista/').content.decode()
    assert 'aria-current="page">Lista de compras</a>' in html
    assert 'href="/por-comprar/lista/csv/"' in html
    assert 'href="https://ejemplo.cl/c3"' in html and 'Riego</a>: 2' in html


def test_pantalla_vacia(cliente_admin):
    html = cliente_admin.get('/por-comprar/lista/').content.decode()
    assert 'No falta nada' in html and '/csv/' not in html


def test_pantalla_en_consultas_acotadas(cliente_admin, caja, django_assert_max_num_queries):
    riego = Proyecto.objects.create(nombre='Riego')
    for i in range(6):
        Material.objects.create(
            proyecto=riego, componente=componente(f'C{i}', caja=caja), cantidad=1
        )
        componente(f'M{i}', minimo=2, caja=caja)
    with django_assert_max_num_queries(8):
        cliente_admin.get('/por-comprar/lista/')


def test_csv(cliente_admin, con_lista):
    r = cliente_admin.get('/por-comprar/lista/csv/')
    assert r['Content-Type'] == 'text/csv; charset=utf-8'
    assert r['Content-Disposition'].startswith('attachment; filename="lista-de-compras-')
    assert r['Cache-Control'] == 'no-store'
    texto = r.content.decode('utf-8')
    assert texto.startswith('﻿')  # BOM: Excel lee bien las tildes
    filas = list(csv.reader(io.StringIO(texto[1:]), delimiter=';'))
    assert filas[0][:3] == ['Componente', 'Modelo', 'Comprar']
    assert filas[1][0] == '\'=HYPERLINK("http://malo")'  # D-024: no se ejecuta como fórmula
    assert filas[1][2] == '2' and filas[1][4] == 'Riego (2)'
    assert filas[1][10] == '2,35' and filas[1][12] == 'https://ejemplo.cl/c3'


def test_csv_exige_sesion(client):
    assert client.get('/por-comprar/lista/csv/').status_code == 302


@pytest.mark.parametrize(
    'valor, esperado',
    [
        ('=1+1', "'=1+1"),
        ('+56 9', "'+56 9"),
        ('-x', "'-x"),
        ('@SUM', "'@SUM"),
        ('\tx', "'\tx"),
        ('ESP32', 'ESP32'),
        (-3, -3),
        (2, 2),
        ('', ''),
    ],
)
def test_celda_segura(valor, esperado):
    assert celda_segura(valor) == esperado


def test_csv_con_saltos_y_separadores():
    texto = csv_para_excel(['a'], [['uno;dos\n"tres"']])
    assert list(csv.reader(io.StringIO(texto[1:]), delimiter=';')) == [['a'], ['uno;dos\n"tres"']]
