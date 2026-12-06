"""Iteración 10, paso 1: un documento para varios componentes (DOC-8, D-046)."""

import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from archivos.models import Adjunto
from archivos.servicios import crear_adjunto
from inventario.models import Categoria, Componente

pytestmark = pytest.mark.django_db


def pdf():
    return SimpleUploadedFile('d.pdf', b'%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n')


def foto():
    datos = io.BytesIO()
    Image.new('RGB', (20, 10), 'red').save(datos, format='PNG')
    return SimpleUploadedFile('f.png', datos.getvalue())


@pytest.fixture
def placas():
    categoria = Categoria.objects.first()
    original = Componente.objects.create(nombre='ESP32-C3', categoria=categoria)
    clon = Componente.objects.create(nombre='Clon C3', categoria=categoria)
    otro = Componente.objects.create(nombre='Otro clon', categoria=categoria)
    hoja = crear_adjunto(pdf(), componente=original, titulo='Datasheet C3', tipo='datasheet')
    imagen = crear_adjunto(foto(), componente=original, titulo='Foto C3', texto_alternativo='x')
    return {'original': original, 'clon': clon, 'otro': otro, 'hoja': hoja, 'foto': imagen}


def test_solo_ofrece_documentos_de_otros(cliente_admin, placas):
    c = placas
    propio = crear_adjunto(pdf(), componente=c['clon'], titulo='Manual propio', tipo='manual')
    html = cliente_admin.get(f'/inventario/{c["clon"].pk}/documentos/').content.decode()
    assert 'ESP32-C3: Datasheet C3 (datasheet)' in html
    assert 'Foto C3' not in html and propio.titulo not in html  # Ni fotos ni los propios


def test_usar_y_verlo_en_la_ficha(cliente_admin, placas):
    c = placas
    url = f'/inventario/{c["clon"].pk}/documentos/'
    respuesta = cliente_admin.post(url, {'documento': c['hoja'].pk})
    assert respuesta.status_code == 302
    assert list(c['clon'].documentos_compartidos.all()) == [c['hoja']]
    assert Adjunto.objects.count() == 2  # El mismo archivo, sin copiarlo
    ficha = cliente_admin.get(f'/inventario/{c["clon"].pk}/').content.decode()
    assert 'Datasheet C3' in ficha and 'De <a href="/inventario/' in ficha
    # Ya usado: no se ofrece de nuevo, ni se acepta enviado a mano.
    assert 'Datasheet C3 (datasheet)' not in cliente_admin.get(url).content.decode()
    repetido = cliente_admin.post(url, {'documento': c['hoja'].pk})
    assert repetido.status_code == 200 and 'Escoja una opción válida' in repetido.content.decode()


@pytest.mark.parametrize('cual', ['foto', 'propio'])
def test_no_acepta_fotos_ni_propios(cliente_admin, placas, cual):
    c = placas
    adjunto = c['foto'] if cual == 'foto' else c['hoja']
    dueno = c['clon'] if cual == 'foto' else c['original']
    respuesta = cliente_admin.post(f'/inventario/{dueno.pk}/documentos/', {'documento': adjunto.pk})
    assert respuesta.status_code == 200 and not dueno.documentos_compartidos.exists()


def test_dejar_de_usar_solo_suelta(cliente_admin, placas):
    c = placas
    c['clon'].documentos_compartidos.add(c['hoja'])
    url = f'/inventario/{c["clon"].pk}/documentos/{c["hoja"].pk}/soltar/'
    assert cliente_admin.get(url).status_code == 405
    assert cliente_admin.post(url).status_code == 302
    assert not c['clon'].documentos_compartidos.exists()
    assert Adjunto.objects.filter(pk=c['hoja'].pk).exists()
    # Uno que no usa no se suelta: 404.
    ajeno = f'/inventario/{c["otro"].pk}/documentos/{c["hoja"].pk}/soltar/'
    assert cliente_admin.post(ajeno).status_code == 404


def test_quitarlo_en_su_dueno_lo_quita_de_todos(cliente_admin, placas):
    c = placas
    c['clon'].documentos_compartidos.add(c['hoja'])
    c['otro'].documentos_compartidos.add(c['hoja'])
    url = f'/archivos/{c["hoja"].pk}/quitar/'
    aviso = cliente_admin.get(url).content.decode()
    assert 'También lo usan' in aviso and '>Clon C3</a> y <a' in aviso
    cliente_admin.post(url)
    assert not Adjunto.objects.filter(pk=c['hoja'].pk).exists()
    assert not c['clon'].documentos_compartidos.exists()


def test_en_la_ficha_de_quien_lo_usa_no_se_edita(cliente_admin, placas):
    c = placas
    c['clon'].documentos_compartidos.add(c['hoja'])
    ficha = cliente_admin.get(f'/inventario/{c["clon"].pk}/').content.decode()
    assert f'/archivos/{c["hoja"].pk}/editar/' not in ficha
    assert f'/archivos/{c["hoja"].pk}/quitar/' not in ficha
    assert 'Usar uno de otro componente' in ficha


def test_requiere_sesion(client, placas):
    c = placas
    respuesta = client.get(f'/inventario/{c["clon"].pk}/documentos/')
    assert respuesta.status_code == 302 and '/entrar/' in respuesta.url


def test_consultas_de_la_ficha(cliente_admin, placas, django_assert_max_num_queries):
    # Los propios y los compartidos en una consulta: el mismo límite que la ficha de siempre.
    c = placas
    c['clon'].documentos_compartidos.add(c['hoja'])
    with django_assert_max_num_queries(14):
        cliente_admin.get(f'/inventario/{c["clon"].pk}/')
