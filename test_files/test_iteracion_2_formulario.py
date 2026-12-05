"""Iteración 2: formulario propio de componentes (D-016)."""

import pytest
from auditlog.models import LogEntry

from inventario.formularios import MAXIMO_FILAS
from inventario.models import Categoria, Componente, EstadoExistencia, Existencia, Ubicacion

pytestmark = pytest.mark.django_db

NUEVO = '/inventario/nuevo/'


def gestion(prefijo, total, iniciales=0):
    return {
        f'{prefijo}-TOTAL_FORMS': str(total),
        f'{prefijo}-INITIAL_FORMS': str(iniciales),
        f'{prefijo}-MIN_NUM_FORMS': '0',
        f'{prefijo}-MAX_NUM_FORMS': str(MAXIMO_FILAS),
    }


@pytest.fixture
def caja():
    return Ubicacion.objects.create(
        nombre='Caja 1', padre=Ubicacion.objects.create(nombre='Estante A')
    )


@pytest.fixture
def esp32():
    return Categoria.objects.get(nombre='ESP32')


def datos_nuevo(esp32, caja, **extra):
    datos = {
        'nombre': 'ESP32-C3 SuperMini',
        'modelo': 'ESP32-C3',
        'categoria': esp32.pk,
        'activo': 'on',
        **gestion('especificaciones', 2),
        'especificaciones-0-nombre': 'Voltaje',
        'especificaciones-0-valor': '3,3',
        'especificaciones-0-unidad': 'V',
        **gestion('existencias', 1),
        'existencias-0-ubicacion': caja.pk,
        'existencias-0-estado': 'nuevo',
        'existencias-0-cantidad': '3',
        **gestion('enlaces', 1),
        'enlaces-0-titulo': 'Datasheet',
        'enlaces-0-url': 'ejemplo.cl/c3.pdf',
    }
    datos.update(extra)
    return datos


def test_formulario_exige_sesion(client):
    assert client.get(NUEVO).status_code == 302


def test_formulario_nuevo_responde(cliente_admin, caja):
    html = cliente_admin.get(NUEVO).content.decode()
    assert 'Nuevo componente' in html
    assert 'Microcontroladores › ESP32' in html  # Categorías con su ruta
    assert 'Estante A › Caja 1' in html  # Ubicaciones con su ruta
    assert 'name="especificaciones-TOTAL_FORMS"' in html


def test_crear_componente_con_sus_filas(cliente_admin, esp32, caja):
    respuesta = cliente_admin.post(NUEVO, datos_nuevo(esp32, caja))
    c = Componente.objects.con_cantidades().get(nombre='ESP32-C3 SuperMini')
    assert respuesta.status_code == 302
    assert respuesta['Location'] == c.get_absolute_url()
    assert c.especificaciones.get().valor == '3,3'
    assert c.disponible == 3
    assert c.enlaces.get().url == 'https://ejemplo.cl/c3.pdf'  # CampoURL completa https://


def test_guardar_y_seguir_editando(cliente_admin, esp32, caja):
    respuesta = cliente_admin.post(NUEVO, datos_nuevo(esp32, caja, seguir='1'))
    c = Componente.objects.get(nombre='ESP32-C3 SuperMini')
    assert respuesta['Location'] == f'/inventario/{c.pk}/editar/'


def test_mensaje_de_exito(cliente_admin, esp32, caja):
    respuesta = cliente_admin.post(NUEVO, datos_nuevo(esp32, caja), follow=True)
    assert 'Se guardó «ESP32-C3 SuperMini»' in respuesta.content.decode()


def test_editar_cambia_y_quita_filas(cliente_admin, esp32, caja):
    c = Componente.objects.create(nombre='BME280', categoria=esp32)
    espec = c.especificaciones.create(nombre='Voltaje', valor='3,3', unidad='V')
    existencia = Existencia.objects.create(componente=c, ubicacion=caja, cantidad=2)
    datos = {
        'nombre': 'BME280 (azul)',
        'categoria': esp32.pk,
        'activo': 'on',
        **gestion('especificaciones', 1, 1),
        'especificaciones-0-id': espec.pk,
        'especificaciones-0-nombre': 'Voltaje',
        'especificaciones-0-valor': '3,3',
        'especificaciones-0-unidad': 'V',
        'especificaciones-0-DELETE': 'on',
        **gestion('existencias', 1, 1),
        'existencias-0-id': existencia.pk,
        'existencias-0-ubicacion': caja.pk,
        'existencias-0-estado': 'usado',
        'existencias-0-cantidad': '5',
        **gestion('enlaces', 0),
    }
    respuesta = cliente_admin.post(f'/inventario/{c.pk}/editar/', datos)
    assert respuesta.status_code == 302
    c.refresh_from_db()
    assert c.nombre == 'BME280 (azul)'
    assert not c.especificaciones.exists()
    existencia.refresh_from_db()
    assert (existencia.estado, existencia.cantidad) == (EstadoExistencia.USADO, 5)


def test_un_error_en_una_fila_no_guarda_nada(cliente_admin, esp32, caja):
    datos = datos_nuevo(esp32, caja, **{'existencias-0-cantidad': ''})
    respuesta = cliente_admin.post(NUEVO, datos)
    html = respuesta.content.decode()
    assert respuesta.status_code == 200
    assert not Componente.objects.filter(nombre='ESP32-C3 SuperMini').exists()
    assert 'role="alert"' in html
    assert 'href="#existencias"' in html  # El resumen lleva a la sección con errores
    assert 'id="id_existencias-0-cantidad_errores"' in html  # Error junto al campo


def test_sin_nombre_ni_categoria(cliente_admin, esp32, caja):
    datos = datos_nuevo(esp32, caja, nombre='', categoria='')
    html = cliente_admin.post(NUEVO, datos).content.decode()
    assert 'href="#id_nombre"' in html
    assert 'href="#id_categoria"' in html
    assert not Componente.objects.exists()


def test_enlace_peligroso_rechazado(cliente_admin, esp32, caja):
    datos = datos_nuevo(esp32, caja, **{'enlaces-0-url': 'javascript:alert(1)'})
    cliente_admin.post(NUEVO, datos)
    assert not Componente.objects.exists()


def test_existencia_repetida_rechazada(cliente_admin, esp32, caja):
    datos = datos_nuevo(
        esp32,
        caja,
        **gestion('existencias', 2),
        **{
            'existencias-1-ubicacion': caja.pk,
            'existencias-1-estado': 'nuevo',
            'existencias-1-cantidad': '1',
        },
    )
    respuesta = cliente_admin.post(NUEVO, datos)
    assert respuesta.status_code == 200
    assert not Componente.objects.exists()


def test_filas_acotadas(cliente_admin, esp32, caja):
    datos = datos_nuevo(esp32, caja, **gestion('especificaciones', MAXIMO_FILAS + 1))
    respuesta = cliente_admin.post(NUEVO, datos)
    assert respuesta.status_code == 200
    assert not Componente.objects.exists()


def test_filas_vacias_se_ignoran(cliente_admin, esp32, caja):
    datos = datos_nuevo(esp32, caja, **gestion('especificaciones', 3))
    assert cliente_admin.post(NUEVO, datos).status_code == 302
    assert Componente.objects.get().especificaciones.count() == 1


def test_editar_inexistente_es_404(cliente_admin):
    assert cliente_admin.get('/inventario/999999/editar/').status_code == 404


def test_solo_get_y_post(cliente_admin):
    assert cliente_admin.put(NUEVO).status_code == 405


def test_sin_ubicaciones_indica_como_crearlas(cliente_admin):
    html = cliente_admin.get(NUEVO).content.decode()
    assert 'Todavía no hay ubicaciones' in html


def test_cambio_queda_auditado_con_su_autor(cliente_admin, admin, esp32, caja):
    cliente_admin.post(NUEVO, datos_nuevo(esp32, caja))
    c = Componente.objects.get()
    assert LogEntry.objects.get_for_object(c).get().actor == admin


def test_la_lista_y_la_ficha_llevan_al_formulario(cliente_admin, esp32):
    c = Componente.objects.create(nombre='BME280', categoria=esp32)
    assert 'href="/inventario/nuevo/"' in cliente_admin.get('/inventario/').content.decode()
    assert (
        f'href="/inventario/{c.pk}/editar/"'
        in cliente_admin.get(c.get_absolute_url()).content.decode()
    )
