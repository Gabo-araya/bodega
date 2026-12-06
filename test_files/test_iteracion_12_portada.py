"""Iteración 12, paso 2: la portada de cada proyecto en la lista y en su resumen (D-062)."""

import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from archivos.servicios import crear_adjunto
from proyectos.models import Proyecto

pytestmark = pytest.mark.django_db


def png():
    datos = io.BytesIO()
    Image.new('RGB', (20, 10), 'green').save(datos, format='PNG')
    return SimpleUploadedFile('f.png', datos.getvalue())


@pytest.fixture
def riego():
    return Proyecto.objects.create(nombre='Riego')


def subir(p, titulo, alt='Placa montada'):
    return crear_adjunto(png(), proyecto=p, titulo=titulo, texto_alternativo=alt)


def test_sin_fotos(cliente_admin, riego):
    lista = cliente_admin.get('/proyectos/').content.decode()
    assert 'miniatura-vacia' in lista and '/miniatura/' not in lista
    resumen = cliente_admin.get(f'/proyectos/{riego.pk}/').content.decode()
    assert 'portada-proyecto' not in resumen


def test_sin_elegir_la_primera(cliente_admin, riego):
    subir(riego, 'B montaje')
    a = subir(riego, 'A prototipo', alt='Prototipo en protoboard')
    lista = cliente_admin.get('/proyectos/').content.decode()
    assert f'src="/archivos/{a.pk}/miniatura/" alt="" width="56" height="56"' in lista
    resumen = cliente_admin.get(f'/proyectos/{riego.pk}/').content.decode()
    assert f'src="/archivos/{a.pk}/miniatura/" alt="Prototipo en protoboard"' in resumen
    assert 'la primera de sus fotos;' in resumen and 'elija la portada</a>' in resumen
    assert (
        'La primera de sus fotos'
        in cliente_admin.get(f'/proyectos/{riego.pk}/editar/').content.decode()
    )


def test_la_elegida(cliente_admin, riego):
    subir(riego, 'A prototipo')
    b = subir(riego, 'B montaje')
    riego.portada = b
    riego.save()
    assert f'/archivos/{b.pk}/miniatura/' in cliente_admin.get('/proyectos/').content.decode()
    resumen = cliente_admin.get(f'/proyectos/{riego.pk}/').content.decode()
    assert f'src="/archivos/{b.pk}/miniatura/"' in resumen
    assert 'la primera de sus fotos;' not in resumen


def test_las_fotos_de_la_bitacora_no_cuentan(cliente_admin, riego):
    # Solo las de su pestaña «Archivos», las mismas que se pueden elegir como portada.
    from proyectos.models import EntradaBitacora

    entrada = EntradaBitacora.objects.create(proyecto=riego, texto='Hoy')
    crear_adjunto(png(), entrada=entrada, titulo='Bitácora', texto_alternativo='x')
    assert 'portada-proyecto' not in cliente_admin.get(f'/proyectos/{riego.pk}/').content.decode()


def test_el_articulo_usa_solo_la_elegida(riego):
    from proyectos.articulo import armar

    f = subir(riego, 'A prototipo')
    f.publicable = True
    f.save()
    assert armar(riego, src=lambda a: a.titulo).portada is None


def test_lista_sin_consultas_por_fila(cliente_admin, django_assert_max_num_queries):
    for i in range(5):
        subir(Proyecto.objects.create(nombre=f'P{i}'), 'Foto')
    with django_assert_max_num_queries(10) as consultas:
        cliente_admin.get('/proyectos/')
    assert sum('archivos_adjunto' in q['sql'] for q in consultas) <= 1
