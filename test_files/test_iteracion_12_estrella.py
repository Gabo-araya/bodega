"""Iteración 12, paso 8: la estrella marca la foto principal (D-067)."""

import io

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from archivos.servicios import crear_adjunto
from compras.models import Pedido, Tienda
from inventario.models import Categoria, Componente, Existencia, Ubicacion
from proyectos.models import Proyecto

pytestmark = pytest.mark.django_db


def png():
    datos = io.BytesIO()
    Image.new('RGB', (20, 10), 'red').save(datos, format='PNG')
    return SimpleUploadedFile('f.png', datos.getvalue())


def foto(titulo, **dueno):
    return crear_adjunto(png(), titulo=titulo, texto_alternativo=titulo, **dueno)


def url(a):
    return f'/archivos/{a.pk}/principal/'


@pytest.fixture
def componente():
    return Componente.objects.create(nombre='ESP32', categoria=Categoria.objects.first())


def test_marcar_y_quitar_en_un_componente(cliente_admin, componente):
    foto('A', componente=componente)
    b = foto('B', componente=componente)
    html = cliente_admin.get(f'/inventario/{componente.pk}/').content.decode()
    assert html.count('aria-pressed="false"') == 2 and 'aria-pressed="true"' not in html
    r = cliente_admin.post(url(b), {'componente': componente.pk})
    assert r.status_code == 302 and r.url == f'/inventario/{componente.pk}/#adjuntos'
    componente.refresh_from_db()
    assert componente.foto == b
    html = cliente_admin.get(f'/inventario/{componente.pk}/').content.decode()
    assert 'es ahora la foto principal de «ESP32»' in html
    assert html.count('aria-pressed="true"') == 1
    # En la lista se ve la marcada.
    lista = cliente_admin.get('/inventario/').content.decode()
    assert f'/archivos/{b.pk}/miniatura/' in lista
    # Otra vez: se quita y vuelve a la primera.
    cliente_admin.post(url(b), {'componente': componente.pk})
    componente.refresh_from_db()
    assert componente.foto is None


def test_en_un_componente_tambien_las_de_su_ubicacion(cliente_admin, componente):
    caja = Ubicacion.objects.create(nombre='Caja')
    Existencia.objects.create(componente=componente, ubicacion=caja, cantidad=1)
    de_caja = foto('Caja', ubicacion=caja)
    html = cliente_admin.get(f'/inventario/{componente.pk}/').content.decode()
    assert f'action="/archivos/{de_caja.pk}/principal/"' in html
    cliente_admin.post(url(de_caja), {'componente': componente.pk})
    componente.refresh_from_db()
    caja.refresh_from_db()
    assert componente.foto == de_caja and caja.foto is None  # Es del componente, no de la caja


def test_no_una_foto_ajena_sin_relacion(cliente_admin, componente):
    otro = Componente.objects.create(nombre='C3', categoria=Categoria.objects.first())
    ajena = foto('Ajena', componente=otro)
    assert cliente_admin.post(url(ajena), {'componente': componente.pk}).status_code == 404
    componente.refresh_from_db()
    assert componente.foto is None


def test_en_un_proyecto_es_la_portada(cliente_admin):
    p = Proyecto.objects.create(nombre='Riego')
    foto('A', proyecto=p)
    b = foto('B', proyecto=p)
    html = cliente_admin.get(f'/proyectos/{p.pk}/archivos/').content.decode()
    assert f'action="/archivos/{b.pk}/principal/"' in html
    cliente_admin.post(url(b))
    p.refresh_from_db()
    assert p.portada == b
    lista = cliente_admin.get('/proyectos/').content.decode()
    assert f'/archivos/{b.pk}/miniatura/' in lista


def test_en_una_ubicacion(cliente_admin):
    caja = Ubicacion.objects.create(nombre='Caja')
    foto('A', ubicacion=caja)
    b = foto('B', ubicacion=caja)
    html = cliente_admin.get(f'/inventario/ubicaciones/{caja.pk}/').content.decode()
    assert f'action="/archivos/{b.pk}/principal/"' in html
    r = cliente_admin.post(url(b))
    assert r.url == f'/inventario/ubicaciones/{caja.pk}/#adjuntos'
    caja.refresh_from_db()
    assert caja.foto == b
    # En la pestaña del inventario y junto a la existencia, la marcada.
    pestana = cliente_admin.get('/inventario/ubicaciones/').content.decode()
    assert f'/archivos/{b.pk}/miniatura/' in pestana


def test_la_existencia_muestra_la_marcada(cliente_admin, componente):
    caja = Ubicacion.objects.create(nombre='Caja')
    Existencia.objects.create(componente=componente, ubicacion=caja, cantidad=1)
    foto('A', ubicacion=caja)
    b = foto('B', ubicacion=caja)
    caja.foto = b
    caja.save()
    html = cliente_admin.get(f'/inventario/{componente.pk}/').content.decode()
    assert f'href="/archivos/{b.pk}/" data-visor="Caja"' in html


def test_ubicacion_valida_su_foto(componente):
    caja = Ubicacion.objects.create(nombre='Caja')
    caja.foto = foto('Ajena', componente=componente)
    with pytest.raises(ValidationError):
        caja.full_clean()


def test_documentos_y_pedidos_no(cliente_admin, componente):
    hoja = crear_adjunto(
        SimpleUploadedFile('d.pdf', b'%PDF-1.4\n%%EOF'), componente=componente, titulo='Hoja'
    )
    assert cliente_admin.post(url(hoja)).status_code == 404
    pedido = Pedido.objects.create(tienda=Tienda.objects.create(nombre='Tienda'))
    de_pedido = foto('Boleta', pedido=pedido)
    assert cliente_admin.post(url(de_pedido)).status_code == 404
    html = cliente_admin.get(f'/inventario/{componente.pk}/').content.decode()
    assert 'aria-pressed' not in html  # Un documento no tiene estrella


def test_solo_post(cliente_admin, componente):
    a = foto('A', componente=componente)
    assert cliente_admin.get(url(a)).status_code == 405


def test_con_sesion(client, componente):
    a = foto('A', componente=componente)
    assert client.post(url(a)).status_code == 302
    componente.refresh_from_db()
    assert componente.foto is None
