"""Iteración 12, paso 5: fotos de sus ubicaciones y de otros componentes en la ficha (D-065)."""

import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from archivos.servicios import crear_adjunto
from inventario.models import Categoria, Componente, Existencia, Ubicacion

pytestmark = pytest.mark.django_db


def png():
    datos = io.BytesIO()
    Image.new('RGB', (20, 10), 'green').save(datos, format='PNG')
    return SimpleUploadedFile('f.png', datos.getvalue())


@pytest.fixture
def placa():
    categoria = Categoria.objects.first()
    esp = Componente.objects.create(nombre='ESP32', categoria=categoria)
    otro = Componente.objects.create(nombre='ESP32-C3', categoria=categoria)
    caja = Ubicacion.objects.create(nombre='Caja azul')
    Existencia.objects.create(componente=esp, ubicacion=caja, cantidad=2)
    return {
        'esp': esp,
        'otro': otro,
        'caja': caja,
        'de_caja': crear_adjunto(png(), ubicacion=caja, titulo='Caja', texto_alternativo='Caja'),
        'de_otro': crear_adjunto(png(), componente=otro, titulo='C3', texto_alternativo='C3'),
    }


def test_la_ficha_muestra_las_de_su_ubicacion(cliente_admin, placa):
    html = cliente_admin.get(f'/inventario/{placa["esp"].pk}/').content.decode()
    assert 'Fotos de sus ubicaciones' in html
    assert (
        # Iteración 13 (D-070): lleva a lo que hay ahí.
        f'De la ubicación <a href="/inventario/?ubicacion={placa["caja"].pk}">Caja azul</a>' in html
    )
    assert 'Fotos de otros componentes' not in html  # Todavía no usa ninguna
    # Una ubicación donde no está no aparece.
    ajena = cliente_admin.get(f'/inventario/{placa["otro"].pk}/').content.decode()
    assert 'Fotos de sus ubicaciones' not in ajena


def test_usar_la_foto_de_otro_componente(cliente_admin, placa):
    url = f'/inventario/{placa["esp"].pk}/documentos/'
    assert 'ESP32-C3: C3 (foto)' in cliente_admin.get(url).content.decode()
    assert cliente_admin.post(url, {'documento': placa['de_otro'].pk}).status_code == 302
    html = cliente_admin.get(f'/inventario/{placa["esp"].pk}/').content.decode()
    assert 'Fotos de otros componentes' in html
    assert f'De <a href="/inventario/{placa["otro"].pk}/#adjuntos">ESP32-C3</a>' in html


def test_elegirlas_como_foto_representativa(cliente_admin, placa):
    esp = placa['esp']
    esp.documentos_compartidos.add(placa['de_otro'])
    propia = crear_adjunto(png(), componente=esp, titulo='Propia', texto_alternativo='x')
    html = cliente_admin.get(f'/inventario/{esp.pk}/editar/').content.decode()
    # Las suyas primero, luego las de otros y al final las de sus ubicaciones.
    plano = html[html.index('name="foto"') :]
    assert plano.index('>Propia<') < plano.index('>C3 (de ESP32-C3)<')
    assert plano.index('>C3 (de ESP32-C3)<') < plano.index('>Caja (de la ubicación Caja azul)<')
    for foto in (placa['de_caja'], placa['de_otro'], propia):
        esp.foto = foto
        esp.full_clean()


def test_no_acepta_fotos_ajenas_sin_relacion(placa):
    from django.core.exceptions import ValidationError

    otro = placa['otro']
    for foto in (placa['de_caja'],):  # Una ubicación donde no está
        otro.foto = foto
        with pytest.raises(ValidationError):
            otro.full_clean()
    placa['esp'].foto = placa['de_otro']  # De otro componente, sin usarla
    with pytest.raises(ValidationError):
        placa['esp'].full_clean()


def test_soltar_la_foto_representativa_vuelve_a_la_primera(cliente_admin, placa):
    esp = placa['esp']
    esp.documentos_compartidos.add(placa['de_otro'])
    esp.foto = placa['de_otro']
    esp.save()
    url = f'/inventario/{esp.pk}/documentos/{placa["de_otro"].pk}/soltar/'
    assert cliente_admin.post(url).status_code == 302
    esp.refresh_from_db()
    assert esp.foto is None and placa['de_otro'].pk  # La foto sigue en su componente


def test_en_la_lista_se_ve_la_elegida(cliente_admin, placa):
    esp = placa['esp']
    esp.foto = placa['de_caja']
    esp.save()
    html = cliente_admin.get('/inventario/').content.decode()
    assert f'/archivos/{placa["de_caja"].pk}/miniatura/' in html


# Volver a donde vino al editar una ubicación (D-065).
TAB = '/inventario/ubicaciones/?q=caja'
VOLVER = '?volver=/inventario/ubicaciones/%3Fq%3Dcaja'


def test_la_pestana_pasa_a_donde_volver(cliente_admin, placa):
    html = cliente_admin.get(TAB).content.decode()
    assert f'href="/inventario/ubicaciones/{placa["caja"].pk}/{VOLVER}"' in html
    assert f'href="/inventario/ubicaciones/nueva/{VOLVER}"' in html


def test_guardar_y_cancelar_vuelven(cliente_admin, placa):
    url = f'/inventario/ubicaciones/{placa["caja"].pk}/{VOLVER}'
    html = cliente_admin.get(url).content.decode()
    assert '<a class="btn btn-link" href="/inventario/ubicaciones/?q=caja">Cancelar</a>' in html
    r = cliente_admin.post(url, {'nombre': 'Caja verde', 'padre': '', 'descripcion': ''})
    assert r.status_code == 302 and r.url == '/inventario/ubicaciones/?q=caja'


def test_sin_volver_va_a_la_pestana(cliente_admin, placa):
    url = f'/inventario/ubicaciones/{placa["caja"].pk}/'
    r = cliente_admin.post(url, {'nombre': 'Caja verde', 'padre': '', 'descripcion': ''})
    assert r.url.startswith('/inventario/ubicaciones/#nodo-')


@pytest.mark.parametrize(
    'destino', ['https://malo.example/', '//malo.example/', '/\\malo.example', 'javascript:x']
)
def test_volver_no_sale_del_sitio(cliente_admin, placa, destino):
    url = f'/inventario/ubicaciones/{placa["caja"].pk}/'
    r = cliente_admin.post(
        url, {'nombre': 'Caja', 'padre': '', 'descripcion': ''}, QUERY_STRING=f'volver={destino}'
    )
    assert r.url.startswith('/inventario/ubicaciones/#nodo-')
    html = cliente_admin.get(url, {'volver': destino}).content.decode()
    assert 'malo.example' not in html
