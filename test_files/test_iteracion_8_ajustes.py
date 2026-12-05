"""Iteración 8, paso 1: ajustes a mano del inventario con su motivo (INV-5, D-037)."""

import pytest

from inventario.models import (
    AjusteInventario,
    Categoria,
    Componente,
    EstadoExistencia,
    Existencia,
    MotivoAjuste,
    Ubicacion,
)
from inventario.servicios import NoSePuedeAjustar, ajustar

pytestmark = pytest.mark.django_db


@pytest.fixture
def existencia():
    c = Componente.objects.create(nombre='LED rojo', categoria=Categoria.objects.first())
    return Existencia.objects.create(
        componente=c, ubicacion=Ubicacion.objects.create(nombre='Caja'), cantidad=5
    )


def url(e):
    return f'/inventario/{e.componente_id}/existencias/{e.pk}/ajustar/'


def test_salen_con_motivo(existencia):
    ajuste = ajustar(existencia.pk, -2, MotivoAjuste.ROTO, 'Se quemó a 12 V')
    existencia.refresh_from_db()
    assert existencia.cantidad == 3
    assert (ajuste.diferencia, ajuste.motivo, ajuste.nota) == (-2, 'roto', 'Se quemó a 12 V')
    assert (ajuste.ubicacion, ajuste.estado) == (existencia.ubicacion, EstadoExistencia.NUEVO)


def test_conteo_puede_sumar_y_llegar_a_cero(existencia):
    ajustar(existencia.pk, 3, MotivoAjuste.CONTEO)
    ajustar(existencia.pk, -8, MotivoAjuste.PERDIDO)
    existencia.refresh_from_db()
    assert existencia.cantidad == 0  # Se conserva: dice dónde iba
    assert AjusteInventario.objects.count() == 2


@pytest.mark.parametrize(
    'diferencia, motivo, mensaje',
    [
        (-6, MotivoAjuste.PERDIDO, 'hay 5'),
        (2, MotivoAjuste.PERDIDO, 'saca unidades'),
        (-1, MotivoAjuste.INSTALADO, 'Materiales'),
        (0, MotivoAjuste.CONTEO, 'mayor que 0'),
    ],
)
def test_no_se_puede(existencia, diferencia, motivo, mensaje):
    with pytest.raises(NoSePuedeAjustar, match=mensaje):
        ajustar(existencia.pk, diferencia, motivo)
    existencia.refresh_from_db()
    assert existencia.cantidad == 5 and not AjusteInventario.objects.exists()


def test_pagina_ajusta_y_vuelve_a_la_ficha(cliente_admin, existencia):
    html = cliente_admin.get(url(existencia)).content.decode()
    assert 'Ajustar «LED rojo»' in html and 'hay 5' in html
    assert 'Instalado en un proyecto' not in html  # No se elige a mano
    respuesta = cliente_admin.post(
        url(existencia), {'sentido': 'salen', 'cantidad': 2, 'motivo': 'regalado', 'nota': ''}
    )
    assert respuesta.url == f'/inventario/{existencia.componente_id}/#titulo-existencias'
    existencia.refresh_from_db()
    assert existencia.cantidad == 3
    ficha = cliente_admin.get(respuesta.url).content.decode()
    assert 'LED rojo: -2 en Caja (se regaló o prestó).' in ficha
    assert '<strong>-2</strong> · Se regaló o prestó' in ficha
    assert f'href="{url(existencia)}">Ajustar<span class="visually-hidden"> Caja, nuevo' in ficha


def test_otro_pide_nota(cliente_admin, existencia):
    html = cliente_admin.post(
        url(existencia), {'sentido': 'entran', 'cantidad': 1, 'motivo': 'otro'}
    ).content.decode()
    assert 'Con el motivo «Otro», cuente qué pasó.' in html and 'is-invalid' in html


def test_error_del_servicio_en_el_formulario(cliente_admin, existencia):
    html = cliente_admin.post(
        url(existencia), {'sentido': 'salen', 'cantidad': 9, 'motivo': 'perdido'}
    ).content.decode()
    assert 'En esa ubicación hay 5: no pueden salir 9.' in html
    assert not AjusteInventario.objects.exists()


def test_existencia_de_otro_componente_es_404(cliente_admin, existencia):
    otro = Componente.objects.create(nombre='Otro', categoria=Categoria.objects.first())
    assert (
        cliente_admin.get(f'/inventario/{otro.pk}/existencias/{existencia.pk}/ajustar/').status_code
        == 404
    )


def test_ficha_muestra_solo_los_ultimos(cliente_admin, existencia):
    for _ in range(12):
        ajustar(existencia.pk, 1, MotivoAjuste.CONTEO)
    html = cliente_admin.get(f'/inventario/{existencia.componente_id}/').content.decode()
    assert html.count('· Conteo corregido') == 10
    assert 'Se muestran los 10 más recientes' in html


def test_exige_sesion_y_csrf(client, existencia, admin):
    assert client.get(url(existencia)).status_code == 302
    from django.test import Client

    cliente = Client(enforce_csrf_checks=True)
    cliente.force_login(admin)
    datos = {'sentido': 'salen', 'cantidad': 1, 'motivo': 'perdido'}
    assert cliente.post(url(existencia), datos).status_code == 403
