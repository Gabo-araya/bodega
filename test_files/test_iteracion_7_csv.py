"""Iteración 7, paso 5: el inventario en CSV para Excel (INV-8, SEG-5, D-033)."""

import csv
import io

import pytest

from inventario.models import Categoria, Componente, EstadoExistencia, Existencia, Ubicacion

pytestmark = pytest.mark.django_db


@pytest.fixture
def inventario():
    categoria = Categoria.objects.get(nombre='Temperatura, humedad y presión')
    estante = Ubicacion.objects.create(nombre='Estante A')
    caja = Ubicacion.objects.create(nombre='Caja 1', padre=estante)
    bme = Componente.objects.create(
        nombre='Sensor BME280', modelo='BME280', categoria=categoria, cantidad_minima=5,
        resumen='=HYPERLINK("http://malo")',
    )  # fmt: skip
    Existencia.objects.create(componente=bme, ubicacion=caja, cantidad=2)
    Existencia.objects.create(
        componente=bme, ubicacion=estante, cantidad=1, estado=EstadoExistencia.DANADO
    )
    Componente.objects.create(nombre='Relé', categoria=categoria)
    Componente.objects.create(nombre='Viejo', categoria=categoria, activo=False)
    return bme


def filas(respuesta):
    texto = respuesta.content.decode('utf-8')
    assert texto.startswith('﻿')  # BOM: Excel lee bien las tildes
    return list(csv.reader(io.StringIO(texto[1:]), delimiter=';'))


def test_una_fila_por_componente(cliente_admin, inventario):
    respuesta = cliente_admin.get('/inventario/csv/')
    assert respuesta['Content-Type'] == 'text/csv; charset=utf-8'
    assert respuesta['Cache-Control'] == 'no-store'
    assert respuesta['Content-Disposition'].startswith('attachment; filename="inventario-')
    encabezados, *datos = filas(respuesta)
    assert encabezados[0] == 'Componente' and 'Ubicaciones' in encabezados
    assert [f[0] for f in datos] == ['Relé', 'Sensor BME280']  # Sin los inactivos
    bme = dict(zip(encabezados, datos[1], strict=True))
    assert bme['Ubicaciones'] == 'Estante A › Caja 1: 2; Estante A: 1 (dañado)'
    assert (bme['Disponible'], bme['Total'], bme['Mínimo']) == ('2', '3', '5')
    assert bme['Categoría'] == 'Sensores › Temperatura, humedad y presión'
    assert bme['Ficha'] == f'http://testserver{inventario.get_absolute_url()}'


def test_formula_neutralizada(cliente_admin, inventario):
    encabezados, _, bme = filas(cliente_admin.get('/inventario/csv/'))
    assert dict(zip(encabezados, bme, strict=True))['Resumen'] == '\'=HYPERLINK("http://malo")'


@pytest.mark.parametrize(
    'filtro, esperado',
    [
        ({'q': 'rele'}, ['Relé']),  # Sin tildes, como la lista
        ({'stock': 'pocos'}, ['Sensor BME280']),
        ({'stock': 'pocos', 'pagina': '2'}, ['Sensor BME280']),  # Sin paginar
        ({'ubicacion': 'no-es-numero'}, ['Relé', 'Sensor BME280']),  # Lo inválido se ignora
    ],
)
def test_mismos_filtros_que_la_pantalla(cliente_admin, inventario, filtro, esperado):
    _, *datos = filas(cliente_admin.get('/inventario/csv/', filtro))
    assert [f[0] for f in datos] == esperado


def test_enlace_con_los_filtros_y_sin_la_pagina(cliente_admin, inventario):
    html = cliente_admin.get('/inventario/', {'q': 'sensor', 'pagina': '1'}).content.decode()
    assert 'href="/inventario/csv/?q=sensor"' in html
    assert 'Descargar este componente (CSV para Excel)' in html
    # Con HTMX también: el enlace está dentro de los resultados.
    parcial = cliente_admin.get('/inventario/', {'q': 'e'}, HTTP_HX_REQUEST='true')
    assert 'href="/inventario/csv/?q=e"' in parcial.content.decode()


def test_sin_resultados_no_ofrece_descargar(cliente_admin, inventario):
    assert '/inventario/csv/' not in cliente_admin.get('/inventario/?q=zzz').content.decode()


def test_consultas_acotadas(cliente_admin, inventario, django_assert_max_num_queries):
    # Las mismas con 2 componentes que con 30: no una consulta por fila.
    for i in range(30):
        Componente.objects.create(nombre=f'Resistor {i}', categoria=inventario.categoria)
    with django_assert_max_num_queries(8):  # Desde la iteración 8, también las etiquetas
        cliente_admin.get('/inventario/csv/')


def test_exige_sesion(client):
    assert client.get('/inventario/csv/').status_code == 302


def test_solo_get(cliente_admin):
    assert cliente_admin.post('/inventario/csv/').status_code == 405
