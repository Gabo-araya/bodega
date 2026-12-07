"""Iteración 2: subir, ver, editar y quitar adjuntos desde la ficha (DOC-1, ACC-3, D-017, D-018)."""

import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from archivos.formularios import ACEPTA
from archivos.models import Adjunto
from archivos.servicios import crear_adjunto
from inventario.models import Categoria, Componente

pytestmark = pytest.mark.django_db


def jpg():
    datos = io.BytesIO()
    Image.new('RGB', (64, 48), 'blue').save(datos, format='JPEG')
    return datos.getvalue()


@pytest.fixture
def componente():
    return Componente.objects.create(
        nombre='ESP32-C3', categoria=Categoria.objects.get(nombre='ESP32')
    )


@pytest.fixture
def url_subir(componente):
    return f'/inventario/{componente.pk}/adjuntos/nuevo/'


def subir(cliente, url, contenido, nombre, **datos):
    datos = {'titulo': 'Pinout', 'tipo': 'pinout', **datos}
    return cliente.post(url, {'archivo': SimpleUploadedFile(nombre, contenido), **datos})


def test_formulario_exige_sesion(client, url_subir):
    assert client.get(url_subir).status_code == 302


def test_formulario_acepta_camara_o_galeria(cliente_admin, url_subir):
    html = cliente_admin.get(url_subir).content.decode()
    assert 'enctype="multipart/form-data"' in html
    assert 'accept="image/*,' in html and '.pdf' in ACEPTA and '.fzz' in ACEPTA
    assert 'capture' not in html  # D-018: no fuerza la cámara


def test_subir_imagen(cliente_admin, componente, url_subir):
    r = subir(cliente_admin, url_subir, jpg(), 'IMG_0001.jpg', texto_alternativo='Pines')
    a = Adjunto.objects.get()
    assert r['Location'] == f'/inventario/{componente.pk}/#adjuntos'
    assert (a.componente, a.titulo, a.texto_alternativo, a.es_imagen) == (
        componente,
        'Pinout',
        'Pines',
        True,
    )


def test_imagen_sin_texto_alternativo_usa_el_titulo(cliente_admin, url_subir):
    # Iteración 12 (D-064): antes se rechazaba; ahora toma el título.
    assert subir(cliente_admin, url_subir, jpg(), 'f.jpg').status_code == 302
    assert Adjunto.objects.get().texto_alternativo == 'Pinout'


def test_imagen_con_errores_pide_elegirla_de_nuevo(cliente_admin, url_subir):
    # Antes se probaba con el texto alternativo vacío (ya no es error, D-064); ahora, sin título.
    r = subir(cliente_admin, url_subir, jpg(), 'f.jpg', titulo='')
    html = r.content.decode()
    assert r.status_code == 200
    assert 'href="#id_titulo"' in html
    assert 'vuelva a elegirlo' in html  # El navegador no conserva el archivo
    assert not Adjunto.objects.exists()


def test_pdf_no_necesita_texto_alternativo(cliente_admin, url_subir):
    assert subir(cliente_admin, url_subir, b'%PDF-1.4', 'm.pdf').status_code == 302


def test_contenido_falso_rechazado_junto_al_campo(cliente_admin, url_subir):
    html = subir(cliente_admin, url_subir, b'<script>', 'f.jpg', texto_alternativo='x').content
    assert 'no es una imagen válida' in html.decode()
    assert 'id="id_archivo_errores"' in html.decode()
    assert not Adjunto.objects.exists()


def test_sin_archivo(cliente_admin, url_subir):
    r = cliente_admin.post(url_subir, {'titulo': 'Nada', 'tipo': 'otro'})
    assert 'href="#id_archivo"' in r.content.decode()


def test_archivo_excesivo_se_corta_al_llegar(cliente_admin, url_subir, settings):
    settings.ADJUNTOS_TAMANO_MAXIMO = 1000  # Más chico que el archivo
    settings.FILE_UPLOAD_MAX_MEMORY_SIZE = 10  # Que pase por el disco, como uno grande de verdad
    r = subir(cliente_admin, url_subir, b'%PDF-' + b'x' * 5000, 'm.pdf', titulo='Grande')
    html = r.content.decode()
    assert 'El archivo pesa más de 0 MB.' in html  # 1000 bytes → 0 MB enteros
    assert 'value="Grande"' in html  # Los otros campos sí llegaron
    assert not Adjunto.objects.exists()


def test_subir_a_componente_inexistente(cliente_admin):
    assert cliente_admin.get('/inventario/999999/adjuntos/nuevo/').status_code == 404


@pytest.fixture
def adjuntos(componente):
    foto = crear_adjunto(
        SimpleUploadedFile('f.jpg', jpg()),
        componente=componente,
        titulo='Foto de frente',
        texto_alternativo='Placa azul con antena',
        publicable=True,
    )
    pdf = crear_adjunto(
        SimpleUploadedFile('m.pdf', b'%PDF-1.4'),
        componente=componente,
        titulo='Datasheet',
        tipo='datasheet',
    )
    ino = crear_adjunto(
        SimpleUploadedFile('b.ino', b'void setup(){}'), componente=componente, titulo='Blink'
    )
    return foto, pdf, ino


def test_ficha_muestra_galeria_y_documentos(cliente_admin, componente, adjuntos):
    foto, pdf, ino = adjuntos
    html = cliente_admin.get(componente.get_absolute_url()).content.decode()
    assert 'id="adjuntos"' in html
    assert f'src="/archivos/{foto.pk}/miniatura/" alt="Placa azul con antena"' in html
    assert f'href="/archivos/{pdf.pk}/">Datasheet</a>' in html  # El PDF se abre
    assert f'href="/archivos/{ino.pk}/"' not in html  # El código solo se descarga
    assert f'href="/archivos/{ino.pk}/descargar/"' in html
    assert (
        'aria-label="Quitar Blink" title="Quitar"><i class="bi bi-trash"' in html
    )  # Iteración 14: solo ícono


def test_ficha_sin_adjuntos(cliente_admin, componente):
    html = cliente_admin.get(componente.get_absolute_url()).content.decode()
    assert 'Todavía no hay fotos ni documentos' in html
    assert f'href="/inventario/{componente.pk}/adjuntos/nuevo/"' in html


def test_ficha_con_adjuntos_en_consultas_acotadas(
    cliente_admin, componente, adjuntos, django_assert_max_num_queries
):
    # Iteración 9: más las fotos de la bitácora (DOC-7) y los equivalentes (CAT-8).
    with django_assert_max_num_queries(14):
        cliente_admin.get(componente.get_absolute_url())


def test_editar_datos(cliente_admin, componente, adjuntos):
    foto = adjuntos[0]
    datos = {'titulo': 'Vista superior', 'tipo': 'foto', 'texto_alternativo': 'Placa azul'}
    r = cliente_admin.post(f'/archivos/{foto.pk}/editar/', datos)
    foto.refresh_from_db()
    assert r['Location'] == f'/inventario/{componente.pk}/#adjuntos'
    assert (foto.titulo, foto.publicable) == ('Vista superior', False)


def test_editar_imagen_exige_texto_alternativo(cliente_admin, adjuntos):
    foto = adjuntos[0]
    r = cliente_admin.post(f'/archivos/{foto.pk}/editar/', {'titulo': 'X', 'tipo': 'foto'})
    assert r.status_code == 200
    assert 'name="archivo"' not in r.content.decode()  # Editar no cambia el archivo


def test_quitar_pide_confirmacion_y_borra(cliente_admin, componente, adjuntos):
    pdf = adjuntos[1]
    url = f'/archivos/{pdf.pk}/quitar/'
    assert 'no se puede recuperar' in cliente_admin.get(url).content.decode()
    assert Adjunto.objects.filter(pk=pdf.pk).exists()  # GET no borra
    r = cliente_admin.post(url, follow=True)
    assert not Adjunto.objects.filter(pk=pdf.pk).exists()
    assert 'Se quitó «Datasheet»' in r.content.decode()


def test_quitar_y_editar_exigen_sesion(client, adjuntos):
    for url in (f'/archivos/{adjuntos[1].pk}/quitar/', f'/archivos/{adjuntos[1].pk}/editar/'):
        assert client.post(url).status_code == 302
    assert Adjunto.objects.count() == 3
