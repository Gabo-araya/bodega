"""Iteración 11, paso 6: la foto representativa de cada componente (D-057)."""

import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from archivos.servicios import crear_adjunto
from inventario.models import Categoria, Componente

pytestmark = pytest.mark.django_db


def foto(nombre='f.png'):
    datos = io.BytesIO()
    Image.new('RGB', (20, 10), 'red').save(datos, format='PNG')
    return SimpleUploadedFile(nombre, datos.getvalue())


def pdf():
    return SimpleUploadedFile('d.pdf', b'%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n')


@pytest.fixture
def componente():
    return Componente.objects.create(nombre='ESP32', categoria=Categoria.objects.first())


def subir(c, titulo, archivo=None):
    return crear_adjunto(archivo or foto(), componente=c, titulo=titulo, texto_alternativo='x')


def test_sin_fotos_la_lista_no_lleva_imagen(cliente_admin, componente):
    crear_adjunto(pdf(), componente=componente, titulo='Hoja', tipo='datasheet')
    html = cliente_admin.get('/inventario/').content.decode()
    assert 'miniatura-vacia' in html and '/miniatura/' not in html


def test_sin_elegir_la_primera_de_la_ficha(cliente_admin, componente):
    subir(componente, 'B placa')
    a = subir(componente, 'A pinout')
    html = cliente_admin.get('/inventario/').content.decode()
    assert f'src="/archivos/{a.pk}/miniatura/" alt="" width="56" height="56"' in html
    ficha = cliente_admin.get(f'/inventario/{componente.pk}/').content.decode()
    assert ficha.count('se ve en la lista') == 1
    assert ficha.index('A pinout') < ficha.index('se ve en la lista') < ficha.index('B placa')


def test_elegirla_en_el_formulario(cliente_admin, componente):
    subir(componente, 'A pinout')
    b = subir(componente, 'B placa')
    html = cliente_admin.get(f'/inventario/{componente.pk}/editar/').content.decode()
    assert 'Foto representativa' in html and 'La primera de sus fotos' in html
    datos = {
        'nombre': 'ESP32',
        'categoria': componente.categoria_id,
        'activo': 'on',
        'foto': b.pk,
    }
    for prefijo in ('especificaciones', 'existencias', 'enlaces'):
        datos[f'{prefijo}-TOTAL_FORMS'] = datos[f'{prefijo}-INITIAL_FORMS'] = 0
    assert cliente_admin.post(f'/inventario/{componente.pk}/editar/', datos).status_code == 302
    componente.refresh_from_db()
    assert componente.foto == b
    lista = cliente_admin.get('/inventario/').content.decode()
    assert f'/archivos/{b.pk}/miniatura/' in lista


def test_no_acepta_fotos_ajenas_ni_documentos(cliente_admin, componente):
    otro = Componente.objects.create(nombre='Otro', categoria=componente.categoria)
    subir(componente, 'Propia')
    ajena = subir(otro, 'Ajena')
    hoja = crear_adjunto(pdf(), componente=componente, titulo='Hoja', tipo='datasheet')
    for valor in (ajena.pk, hoja.pk):
        componente.foto_id = valor
        with pytest.raises(Exception, match='foto'):
            componente.full_clean()
    html = cliente_admin.get(f'/inventario/{componente.pk}/editar/').content.decode()
    lista = html[html.index('<select name="foto"') :]
    lista = lista[: lista.index('</select>')]
    assert f'value="{ajena.pk}"' not in lista and f'value="{hoja.pk}"' not in lista
    assert 'Propia' in lista


def test_nuevo_o_sin_fotos_no_ofrece_elegir(cliente_admin, componente):
    assert 'Foto representativa' not in cliente_admin.get('/inventario/nuevo/').content.decode()
    html = cliente_admin.get(f'/inventario/{componente.pk}/editar/').content.decode()
    assert 'Foto representativa' not in html


def test_al_quitar_la_elegida_vuelve_la_primera(componente):
    a = subir(componente, 'A pinout')
    b = subir(componente, 'B placa')
    componente.foto = b
    componente.save()
    b.delete()
    componente.refresh_from_db()
    assert componente.foto is None
    assert Componente.objects.con_foto().get(pk=componente.pk).foto_lista_id == a.pk


def test_clonar_no_la_copia(cliente_admin, componente):
    componente.foto = subir(componente, 'A')
    componente.save()
    html = cliente_admin.get(f'/inventario/nuevo/?desde={componente.pk}').content.decode()
    assert 'Foto representativa' not in html


def test_consultas_de_la_lista(cliente_admin, django_assert_max_num_queries):
    for i in range(5):
        c = Componente.objects.create(nombre=f'C{i}', categoria=Categoria.objects.first())
        subir(c, 'Foto')
    # La foto va en la misma consulta (una subconsulta): no una por fila. Iteración 13: +1, las
    # especificaciones de todas las filas.
    with django_assert_max_num_queries(13) as consultas:
        cliente_admin.get('/inventario/')
    assert not any('archivos_adjunto' in q['sql'] and 'LIMIT' not in q['sql'] for q in consultas)
