"""Iteración 9, paso 1: galería del proyecto y del componente (DOC-7, D-043)."""

import io
from datetime import timedelta

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from PIL import Image

from archivos.servicios import crear_adjunto
from inventario.models import Categoria, Componente
from proyectos.models import EntradaBitacora, Proyecto

pytestmark = pytest.mark.django_db


def foto(nombre='f.png'):
    datos = io.BytesIO()
    Image.new('RGB', (20, 10), 'red').save(datos, format='PNG')
    return SimpleUploadedFile(nombre, datos.getvalue())


def pdf():
    return SimpleUploadedFile('d.pdf', b'%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n')


@pytest.fixture
def riego():
    p = Proyecto.objects.create(nombre='Riego')
    esp = Componente.objects.create(nombre='ESP32-C3', categoria=Categoria.objects.first())
    vieja = EntradaBitacora.objects.create(
        proyecto=p, titulo='Soldadura', texto='x', fecha=timezone.now() - timedelta(days=30)
    )
    vieja.componentes.add(esp)
    crear_adjunto(foto(), entrada=vieja, titulo='Foto vieja', texto_alternativo='Placa soldada')
    crear_adjunto(foto(), proyecto=p, titulo='Portada', texto_alternativo='La maceta')
    crear_adjunto(pdf(), proyecto=p, titulo='Esquema', tipo='esquematico')
    otro = Proyecto.objects.create(nombre='Otro')
    crear_adjunto(foto(), proyecto=otro, titulo='Ajena', texto_alternativo='x')
    return {'p': p, 'esp': esp, 'vieja': vieja}


def test_pestana_galeria(cliente_admin, riego):
    p = riego['p']
    html = cliente_admin.get(f'/proyectos/{p.pk}/galeria/').content.decode()
    assert 'aria-current="page">Galería</a>' in html
    assert '2 fotos del proyecto y de su bitácora' in html
    # La más reciente primero; la de la bitácora enlaza a su entrada.
    assert html.index('Portada') < html.index('Foto vieja')
    assert 'Del proyecto' in html
    assert f'href="{riego["vieja"].get_absolute_url()}">Soldadura</a>' in html
    assert 'alt="Placa soldada"' in html and 'alt="La maceta"' in html
    assert 'Esquema' not in html  # Solo imágenes
    assert 'Ajena' not in html  # Solo las del proyecto


def test_galeria_vacia(cliente_admin):
    p = Proyecto.objects.create(nombre='Vacío')
    html = cliente_admin.get(f'/proyectos/{p.pk}/galeria/').content.decode()
    assert 'Todavía no hay fotos' in html
    assert f'href="/proyectos/{p.pk}/archivos/"' in html


def test_galeria_solo_get_y_con_sesion(cliente_admin, riego):
    url = f'/proyectos/{riego["p"].pk}/galeria/'
    assert cliente_admin.post(url).status_code == 405
    cliente_admin.logout()
    assert cliente_admin.get(url).status_code == 302


def test_ficha_del_componente_con_fotos_de_la_bitacora(cliente_admin, riego):
    html = cliente_admin.get(riego['esp'].get_absolute_url()).content.decode()
    assert '<h3 class="h5 mt-2">Fotos de la bitácora</h3>' in html
    assert 'alt="Placa soldada"' in html
    assert 'Soldadura</a> · Riego' in html  # Con el proyecto de la entrada
    assert 'Todavía no hay fotos ni documentos propios' in html
    assert 'La maceta' not in html  # La del proyecto no cita al componente


def test_sin_citas_la_ficha_sigue_igual(cliente_admin, riego):
    riego['vieja'].componentes.clear()
    html = cliente_admin.get(riego['esp'].get_absolute_url()).content.decode()
    assert 'Fotos de la bitácora' not in html
    assert 'Todavía no hay fotos ni documentos:' in html


def test_galeria_en_consultas_acotadas(cliente_admin, riego, django_assert_max_num_queries):
    for i in range(5):
        e = EntradaBitacora.objects.create(proyecto=riego['p'], texto=f'e{i}')
        crear_adjunto(foto(), entrada=e, titulo=f'F{i}', texto_alternativo='x')
    with django_assert_max_num_queries(6):
        cliente_admin.get(f'/proyectos/{riego["p"].pk}/galeria/')
