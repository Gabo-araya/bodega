"""Iteración 1: ficha del componente y Markdown seguro (SEG-2)."""

import pytest

from core.textos import markdown_a_html
from inventario.models import Categoria, Componente, Enlace, EstadoExistencia, Existencia, Ubicacion

# --- Markdown seguro: no necesita base de datos ---


@pytest.mark.parametrize(
    'ataque',
    [
        '<script>alert(1)</script>',
        '<img src=x onerror=alert(1)>',
        '[clic](javascript:alert(1))',
        '<a href="javascript:alert(1)">clic</a>',
        '<iframe src="https://ejemplo.cl"></iframe>',
        '<div style="background:url(x)">x</div>',
        '<p onclick="alert(1)">x</p>',
        '<svg><script>alert(1)</script></svg>',
        '[x](data:text/html;base64,PHNjcmlwdD4=)',
        '<form action="https://ejemplo.cl"><input></form>',
    ],
)
def test_markdown_elimina_lo_peligroso(ataque):
    html = markdown_a_html(f'Texto {ataque} fin').lower()
    for prohibido in (
        '<script',
        'onerror',
        'onclick',
        'javascript:',
        '<iframe',
        'style=',
        'data:',
        '<img',
        '<form',
        '<input',
        '<svg',
    ):
        assert prohibido not in html


def test_markdown_conserva_el_formato_util():
    texto = '# Pines\n\n**VCC** a *3,3 V*.\n\n- uno\n- dos\n\n| Pin | Uso |\n|---|---|\n| 1 | SDA |\n\n```\nWire.begin();\n```\n\n[Datasheet](https://ejemplo.cl/ds.pdf)'
    html = markdown_a_html(texto)
    assert '<h3>Pines</h3>' in html  # Los títulos empiezan en h3
    assert '<strong>VCC</strong>' in html and '<em>3,3 V</em>' in html
    assert '<li>uno</li>' in html
    assert '<td>SDA</td>' in html
    assert '<code>Wire.begin();' in html  # Sin lenguaje: sin colores (D-034)
    assert 'href="https://ejemplo.cl/ds.pdf"' in html
    assert 'rel="noopener noreferrer nofollow"' in html


def test_markdown_sin_ids_que_choquen_con_la_pagina():
    assert 'id=' not in markdown_a_html('# Contenido')


def test_markdown_vacio():
    assert markdown_a_html('') == ''
    assert markdown_a_html(None) == ''


# --- Ficha ---


@pytest.fixture
def componente(db):
    caja = Ubicacion.objects.create(
        nombre='Caja 1', padre=Ubicacion.objects.create(nombre='Estante A')
    )
    c = Componente.objects.create(
        nombre='Sensor BME280',
        modelo='BME280',
        fabricante='Bosch',
        resumen='Temperatura, humedad y presión por I²C',
        explicacion='## Conexión\n\nVCC a **3,3 V**. <script>alert(1)</script>',
        notas='Se calienta un poco.',
        categoria=Categoria.objects.get(nombre='Temperatura, humedad y presión'),
    )
    c.especificaciones.create(nombre='Voltaje', valor='1,7 a 3,6', unidad='V')
    Enlace.objects.create(componente=c, titulo='Datasheet', url='https://ejemplo.cl/bme280.pdf')
    Existencia.objects.create(componente=c, ubicacion=caja, cantidad=2, nota='Con pines soldados')
    Existencia.objects.create(
        componente=c, ubicacion=caja, estado=EstadoExistencia.DANADO, cantidad=1
    )
    return c


def test_ficha_exige_sesion(client, componente):
    assert client.get(componente.get_absolute_url()).status_code == 302


def test_ficha_inexistente_es_404(cliente_admin):
    assert cliente_admin.get('/inventario/999999/').status_code == 404


def test_ficha_muestra_todo(cliente_admin, componente):
    html = cliente_admin.get(componente.get_absolute_url()).content.decode()
    for esperado in (
        'Sensor BME280',
        'Sensores › Temperatura, humedad y presión',
        'Bosch',
        '2 disponibles',
        '3 en total',
        'Estante A › Caja 1',
        'Con pines soldados',
        'Dañado',
        '1,7 a 3,6 V',
        '<h3>Conexión</h3>',  # El título más alto del texto queda en h3, bajo el h2 de la sección
        'Se calienta un poco.',
    ):
        assert esperado in html, esperado


def test_ficha_no_ejecuta_el_script_de_la_explicacion(cliente_admin, componente):
    html = cliente_admin.get(componente.get_absolute_url()).content.decode()
    assert '<script>alert(1)</script>' not in html


def test_enlaces_externos_en_otra_pestana_y_avisado(cliente_admin, componente):
    html = cliente_admin.get(componente.get_absolute_url()).content.decode()
    assert 'href="https://ejemplo.cl/bme280.pdf" target="_blank" rel="noopener noreferrer"' in html
    assert 'se abre en otra pestaña' in html


def test_ficha_de_un_desactivado_lo_avisa(cliente_admin, componente):
    componente.activo = False
    componente.save()
    html = cliente_admin.get(componente.get_absolute_url()).content.decode()
    assert 'Desactivado' in html


def test_la_lista_enlaza_a_la_ficha(cliente_admin, componente):
    html = cliente_admin.get('/inventario/').content.decode()
    assert f'href="{componente.get_absolute_url()}"' in html


def test_el_admin_ofrece_ver_en_el_sitio(cliente_admin, componente):
    html = cliente_admin.get(
        f'/admin/inventario/componente/{componente.pk}/change/'
    ).content.decode()
    assert '/admin/r/' in html  # Enlace "Ver en el sitio" del admin


def test_ficha_con_consultas_acotadas(cliente_admin, componente, django_assert_max_num_queries):
    # Desde la iteración 9, también las fotos de la bitácora (DOC-7) y los equivalentes (CAT-8).
    with django_assert_max_num_queries(14):
        cliente_admin.get(componente.get_absolute_url())


def test_ficha_solo_get(cliente_admin, componente):
    assert cliente_admin.post(componente.get_absolute_url()).status_code == 405
