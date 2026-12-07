"""Iteración 12, paso 1: fotos y documentos en las ubicaciones (D-060)."""

import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from archivos.models import Adjunto
from archivos.servicios import crear_adjunto
from inventario.models import Categoria, Componente, Existencia, Ubicacion

pytestmark = pytest.mark.django_db


def png(nombre='caja.png'):
    datos = io.BytesIO()
    Image.new('RGB', (20, 10), 'blue').save(datos, format='PNG')
    return SimpleUploadedFile(nombre, datos.getvalue())


@pytest.fixture
def caja():
    return Ubicacion.objects.create(nombre='Caja', padre=Ubicacion.objects.create(nombre='Estante'))


def test_subir_desde_su_pagina(cliente_admin, caja):
    html = cliente_admin.get(f'/inventario/ubicaciones/{caja.pk}/').content.decode()
    assert f'href="/inventario/ubicaciones/{caja.pk}/adjuntos/nuevo/"' in html
    assert 'Fotos y documentos' in html
    pagina = cliente_admin.get(
        f'/inventario/ubicaciones/{caja.pk}/adjuntos/nuevo/'
    ).content.decode()
    assert f'href="/inventario/ubicaciones/{caja.pk}/">Caja</a>' in pagina  # Migas hasta ella
    datos = {
        'archivo': png(),
        'titulo': 'Caja abierta',
        'tipo': 'foto',
        'texto_alternativo': 'Caja azul con separadores',
    }
    r = cliente_admin.post(f'/inventario/ubicaciones/{caja.pk}/adjuntos/nuevo/', datos)
    assert r.status_code == 302 and r.url == f'/inventario/ubicaciones/{caja.pk}/#adjuntos'
    foto = Adjunto.objects.get()
    assert foto.ubicacion == caja and foto.dueno == caja and foto.es_imagen
    html = cliente_admin.get(f'/inventario/ubicaciones/{caja.pk}/').content.decode()
    assert f'src="/archivos/{foto.pk}/miniatura/"' in html and 'Caja abierta' in html


def test_nueva_no_ofrece_archivos(cliente_admin):
    html = cliente_admin.get('/inventario/ubicaciones/nueva/').content.decode()
    assert 'Fotos y documentos' not in html


def test_categorias_no_tienen_archivos(cliente_admin):
    cat = Categoria.objects.first()
    assert (
        'Fotos y documentos'
        not in cliente_admin.get(f'/config/categorias/{cat.pk}/').content.decode()
    )


def test_en_la_ficha_del_componente(cliente_admin, caja):
    c = Componente.objects.create(nombre='ESP32', categoria=Categoria.objects.first())
    Existencia.objects.create(componente=c, ubicacion=caja, cantidad=2)
    ficha = cliente_admin.get(f'/inventario/{c.pk}/').content.decode()
    assert '/miniatura/' not in ficha  # Sin fotos, sin imagen
    # Iteración 13 (pedido del usuario): el nombre lleva a lo que hay ahí, no a Config.
    assert f'href="/inventario/?ubicacion={caja.pk}">Estante › Caja<span' in ficha
    foto = crear_adjunto(png(), ubicacion=caja, titulo='Caja', texto_alternativo='x')
    ficha = cliente_admin.get(f'/inventario/{c.pk}/').content.decode()
    # P9 (paso 7): se abre en el visor.
    assert f'<a class="flex-shrink-0" href="/archivos/{foto.pk}/" data-visor=' in ficha
    assert 'alt="Ver la foto de Caja"' in ficha


def test_ficha_sin_consultas_de_mas(cliente_admin, caja, django_assert_max_num_queries):
    c = Componente.objects.create(nombre='ESP32', categoria=Categoria.objects.first())
    for i in range(4):
        u = Ubicacion.objects.create(nombre=f'Cajón {i}', padre=caja)
        crear_adjunto(png(), ubicacion=u, titulo='Foto', texto_alternativo='x')
        Existencia.objects.create(componente=c, ubicacion=u, cantidad=1)
    # La misma base de la ficha (D-046): la foto de cada ubicación va en la consulta de existencias.
    with django_assert_max_num_queries(14):
        cliente_admin.get(f'/inventario/{c.pk}/')


def test_con_fotos_no_se_quita(cliente_admin, caja):
    crear_adjunto(png(), ubicacion=caja, titulo='Caja', texto_alternativo='x')
    html = cliente_admin.get(f'/inventario/ubicaciones/{caja.pk}/quitar/').content.decode()
    assert 'no se puede quitar' in html and '1 adjunto' in html


def test_busqueda_y_archivo_llevan_a_la_ubicacion(cliente_admin, caja):
    foto = crear_adjunto(png(), ubicacion=caja, titulo='Cajón rojo', texto_alternativo='x')
    html = cliente_admin.get('/buscar/?q=cajon rojo').content.decode()
    assert f'/inventario/ubicaciones/{caja.pk}/#adjuntos' in html and 'de Estante › Caja' in html
    pagina = cliente_admin.get(f'/archivos/{foto.pk}/editar/').content.decode()
    assert f'href="/inventario/ubicaciones/{caja.pk}/"' in pagina


def test_un_solo_dueno(caja):
    c = Componente.objects.create(nombre='X', categoria=Categoria.objects.first())
    with pytest.raises(Exception, match='ubicación'):
        crear_adjunto(png(), ubicacion=caja, componente=c, titulo='Doble', texto_alternativo='x')


def test_subir_exige_sesion(client, caja):
    url = f'/inventario/ubicaciones/{caja.pk}/adjuntos/nuevo/'
    assert client.get(url).status_code == 302
    assert client.post(url, {'titulo': 'x'}).status_code in (302, 403)
    assert not Adjunto.objects.exists()
