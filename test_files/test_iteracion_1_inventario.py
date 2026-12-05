"""Iteración 1: catálogo e inventario."""

import pytest
from auditlog.models import LogEntry
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from inventario.models import (
    Categoria,
    Componente,
    Enlace,
    EstadoExistencia,
    Existencia,
    Ubicacion,
)

pytestmark = pytest.mark.django_db


@pytest.fixture
def esp32():
    return Categoria.objects.get(nombre='ESP32')


@pytest.fixture
def caja():
    estante = Ubicacion.objects.create(nombre='Estante A')
    return Ubicacion.objects.create(nombre='Caja 1', padre=estante)


@pytest.fixture
def componente(esp32):
    return Componente.objects.create(
        nombre='ESP32-C3 SuperMini', modelo='ESP32-C3', categoria=esp32
    )


# --- Categorías iniciales ---


def test_categorias_iniciales_cargadas():
    raices = Categoria.objects.filter(padre=None)
    assert raices.count() == 16
    assert raices.first().nombre == 'Microcontroladores'
    assert Categoria.objects.get(nombre='Resistencias').padre.nombre == 'Pasivos'


# --- Jerarquía ---


def test_ruta_de_una_ubicacion(caja):
    cajon = Ubicacion.objects.create(nombre='Cajón 3', padre=caja)
    assert cajon.ruta == 'Estante A › Caja 1 › Cajón 3'
    assert str(cajon) == cajon.ruta


def test_no_puede_quedar_dentro_de_si_misma(caja):
    estante = caja.padre
    estante.padre = caja
    with pytest.raises(ValidationError):
        estante.full_clean()
    caja.padre = caja
    with pytest.raises(ValidationError):
        caja.full_clean()


def test_nombre_unico_entre_hermanas_incluso_en_el_primer_nivel(caja):
    with pytest.raises(IntegrityError), transaction.atomic():
        Ubicacion.objects.create(nombre='Estante A')
    with pytest.raises(IntegrityError), transaction.atomic():
        Ubicacion.objects.create(nombre='Caja 1', padre=caja.padre)
    # En otro lugar sí se puede repetir.
    otro = Ubicacion.objects.create(nombre='Estante B')
    Ubicacion.objects.create(nombre='Caja 1', padre=otro)


def test_categoria_con_componentes_no_se_borra(componente, esp32):
    from django.db.models import ProtectedError

    with pytest.raises(ProtectedError):
        esp32.delete()


# --- Existencias y cantidades ---


def test_total_y_disponible(componente, caja):
    otra = Ubicacion.objects.create(nombre='Caja 2', padre=caja.padre)
    Existencia.objects.create(componente=componente, ubicacion=caja, cantidad=3)
    Existencia.objects.create(
        componente=componente, ubicacion=otra, estado=EstadoExistencia.USADO, cantidad=2
    )
    Existencia.objects.create(
        componente=componente, ubicacion=otra, estado=EstadoExistencia.DANADO, cantidad=1
    )
    Existencia.objects.create(
        componente=componente, ubicacion=caja, estado=EstadoExistencia.REPUESTO, cantidad=4
    )
    c = Componente.objects.con_cantidades().get(pk=componente.pk)
    assert c.total == 10
    assert c.disponible == 5  # D-015: solo nuevo y usado


def test_sin_existencias_cuenta_cero(componente):
    c = Componente.objects.con_cantidades().get(pk=componente.pk)
    assert (c.total, c.disponible) == (0, 0)


def test_una_existencia_por_ubicacion_y_estado(componente, caja):
    Existencia.objects.create(componente=componente, ubicacion=caja, cantidad=1)
    with pytest.raises(IntegrityError), transaction.atomic():
        Existencia.objects.create(componente=componente, ubicacion=caja, cantidad=2)


def test_componente_con_existencias_no_se_borra(componente, caja):
    from django.db.models import ProtectedError

    Existencia.objects.create(componente=componente, ubicacion=caja, cantidad=1)
    with pytest.raises(ProtectedError):
        componente.delete()


def test_activos(componente, esp32):
    Componente.objects.create(nombre='Viejo', categoria=esp32, activo=False)
    assert list(Componente.objects.activos()) == [componente]


# --- Enlaces ---


@pytest.mark.parametrize('url', ['javascript:alert(1)', 'file:///etc/passwd', 'ftp://ejemplo.cl/a'])
def test_enlace_solo_http_y_https(componente, url):
    with pytest.raises(ValidationError):
        Enlace(componente=componente, titulo='x', url=url).full_clean()


def test_enlace_https_valido(componente):
    Enlace(componente=componente, titulo='Datasheet', url='https://ejemplo.cl/ds.pdf').full_clean()


# --- Auditoría ---


def test_componente_queda_auditado(componente):
    assert LogEntry.objects.get_for_object(componente).exists()


# --- Admin ---


@pytest.mark.parametrize('modelo', ['categoria', 'ubicacion', 'componente', 'existencia'], ids=str)
def test_admin_lista_y_formulario_responden(cliente_admin, modelo, componente, caja):
    Existencia.objects.create(componente=componente, ubicacion=caja, cantidad=1)
    assert cliente_admin.get(f'/admin/inventario/{modelo}/').status_code == 200
    assert cliente_admin.get(f'/admin/inventario/{modelo}/add/').status_code == 200


def test_admin_crea_componente_con_especificacion_y_existencia(cliente_admin, esp32, caja):
    datos = {
        'nombre': 'BME280',
        'categoria': esp32.pk,
        'activo': 'on',
        'especificaciones-TOTAL_FORMS': '1',
        'especificaciones-INITIAL_FORMS': '0',
        'especificaciones-0-nombre': 'Voltaje',
        'especificaciones-0-valor': '3,3',
        'especificaciones-0-unidad': 'V',
        'especificaciones-0-orden': '0',
        'existencias-TOTAL_FORMS': '1',
        'existencias-INITIAL_FORMS': '0',
        'existencias-0-ubicacion': caja.pk,
        'existencias-0-estado': 'nuevo',
        'existencias-0-cantidad': '2',
        'enlaces-TOTAL_FORMS': '0',
        'enlaces-INITIAL_FORMS': '0',
    }
    respuesta = cliente_admin.post('/admin/inventario/componente/add/', datos)
    assert respuesta.status_code == 302, respuesta.content.decode()[:500]
    bme = Componente.objects.con_cantidades().get(nombre='BME280')
    assert bme.especificaciones.get().valor == '3,3'
    assert bme.disponible == 2


def test_admin_rechaza_ciclo_en_ubicaciones(cliente_admin, caja):
    estante = caja.padre
    respuesta = cliente_admin.post(
        f'/admin/inventario/ubicacion/{estante.pk}/change/',
        {'nombre': 'Estante A', 'padre': caja.pk, 'orden': '0', 'descripcion': ''},
    )
    assert respuesta.status_code == 200  # Vuelve al formulario con el error
    assert 'No puede quedar dentro de sí misma' in respuesta.content.decode()


def test_enlace_sin_esquema_se_completa_con_https():
    from django import forms

    from inventario.models import Enlace

    campo = Enlace._meta.get_field('url').formfield()
    assert isinstance(campo, forms.URLField)
    assert campo.clean('ejemplo.cl/ds.pdf') == 'https://ejemplo.cl/ds.pdf'
