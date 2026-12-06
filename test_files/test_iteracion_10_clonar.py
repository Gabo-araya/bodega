"""Iteración 10, paso 4: clonar un componente (D-051)."""

import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from archivos.servicios import crear_adjunto
from compras.models import LineaPedido, Pedido, Tienda
from core.models import Etiqueta
from inventario.models import Categoria, Componente, Existencia, Ubicacion

pytestmark = pytest.mark.django_db


def pdf():
    return SimpleUploadedFile('d.pdf', b'%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n')


def foto():
    datos = io.BytesIO()
    Image.new('RGB', (20, 10), 'red').save(datos, format='PNG')
    return SimpleUploadedFile('f.png', datos.getvalue())


@pytest.fixture
def original():
    c = Componente.objects.create(
        nombre='ESP32-C3',
        modelo='C3',
        categoria=Categoria.objects.first(),
        fabricante='Espressif',
        resumen='Microcontrolador',
        notas='Se calienta',
        cantidad_minima=2,
    )
    c.etiquetas.add(Etiqueta.objects.create(nombre='wifi'))
    c.especificaciones.create(nombre='Voltaje', valor='3,3', unidad='V')
    c.enlaces.create(titulo='Tienda', url='https://ejemplo.cl/c3')
    Existencia.objects.create(
        componente=c, ubicacion=Ubicacion.objects.create(nombre='Caja'), cantidad=5
    )
    crear_adjunto(pdf(), componente=c, titulo='Datasheet', tipo='datasheet')
    crear_adjunto(foto(), componente=c, titulo='Foto', texto_alternativo='x')
    pedido = Pedido.objects.create(tienda=Tienda.objects.create(nombre='T'))
    LineaPedido.objects.create(pedido=pedido, componente=c, cantidad=1, precio_unitario=1)
    return c


def test_boton_en_la_ficha(cliente_admin, original):
    html = cliente_admin.get(f'/inventario/{original.pk}/').content.decode()
    assert f'href="/inventario/nuevo/?desde={original.pk}"' in html and 'Clonar' in html


def test_el_formulario_llega_lleno_y_nada_se_crea(cliente_admin, original):
    html = cliente_admin.get(f'/inventario/nuevo/?desde={original.pk}').content.decode()
    assert 'Nuevo componente, copia de «ESP32-C3»' in html
    assert 'value="ESP32-C3 (copia)"' in html and 'value="Espressif"' in html
    assert 'value="wifi"' in html and 'value="Voltaje"' in html
    assert 'value="https://ejemplo.cl/c3"' in html
    assert 'Datasheet (datasheet)' in html and 'Foto (foto)' not in html  # Solo documentos
    assert Componente.objects.count() == 1


def _enviar(cliente, original, **cambios):
    """Lo que enviaría el formulario lleno, tal como llega."""
    from inventario.clonar import iniciales

    ficha, filas = iniciales(original)
    datos = {k: '' if v is None else v for k, v in ficha.items()}
    datos['activo'] = 'on'
    for prefijo, valores in (*filas.items(), ('existencias', [])):
        datos[f'{prefijo}-TOTAL_FORMS'] = len(valores)
        datos[f'{prefijo}-INITIAL_FORMS'] = 0
        for i, fila in enumerate(valores):
            datos.update({f'{prefijo}-{i}-{k}': v for k, v in fila.items()})
    datos.update(cambios)
    return cliente.post(f'/inventario/nuevo/?desde={original.pk}', datos)


def test_guardar_la_copia(cliente_admin, original):
    hoja = original.adjuntos.get(titulo='Datasheet')
    respuesta = _enviar(cliente_admin, original, nombre='Clon C3', documentos=[hoja.pk])
    assert respuesta.status_code == 302
    copia = Componente.objects.get(nombre='Clon C3')
    assert copia.fabricante == 'Espressif' and copia.cantidad_minima == 2
    assert [e.nombre for e in copia.etiquetas.all()] == ['wifi']
    assert list(copia.especificaciones.values_list('nombre', 'valor')) == [('Voltaje', '3,3')]
    assert copia.enlaces.get().url == 'https://ejemplo.cl/c3'
    assert list(copia.documentos_compartidos.all()) == [hoja]  # El mismo, sin copiarlo
    # Ni cantidades, ni fotos, ni compras; el original no cambia.
    assert not copia.existencias.exists() and not copia.adjuntos.exists()
    assert not copia.compras.exists()
    assert original.especificaciones.count() == 1 and original.adjuntos.count() == 2


def test_sin_marcar_documentos(cliente_admin, original):
    _enviar(cliente_admin, original, nombre='Clon C3')
    assert not Componente.objects.get(nombre='Clon C3').documentos_compartidos.exists()


def test_no_acepta_documentos_ajenos(cliente_admin, original):
    otro = Componente.objects.create(nombre='Otro', categoria=original.categoria)
    ajeno = crear_adjunto(pdf(), componente=otro, titulo='Ajeno', tipo='manual')
    respuesta = _enviar(cliente_admin, original, nombre='Clon C3', documentos=[ajeno.pk])
    assert respuesta.status_code == 200 and not Componente.objects.filter(nombre='Clon C3')


def test_original_inexistente(cliente_admin):
    assert cliente_admin.get('/inventario/nuevo/?desde=999').status_code == 404
    assert cliente_admin.get('/inventario/nuevo/?desde=x').status_code == 404
