"""Iteración 11, paso 5: crear al vuelo una categoría o una ubicación (D-056)."""

import json

import pytest

from inventario.models import Categoria, Ubicacion

pytestmark = pytest.mark.django_db

HTMX = {'HTTP_HX_REQUEST': 'true'}


def test_enlaces_en_el_formulario_del_componente(cliente_admin):
    Ubicacion.objects.create(nombre='Caja')
    html = cliente_admin.get('/inventario/nuevo/').content.decode()
    assert 'data-crear-en="id_categoria"' in html
    assert 'data-crear-en="id_existencias-0-ubicacion"' in html
    # Sin JavaScript: la página de Config, en otra pestaña.
    assert 'href="/config/categorias/nueva/" target="_blank" rel="noopener"' in html
    assert 'hx-get="/inventario/ubicaciones/nueva/"' in html
    assert '<dialog id="dialogo-crear"' in html
    assert 'data-catalogo="categorias"' in html and 'data-catalogo="ubicaciones"' in html
    # El diálogo va fuera del formulario del componente.
    assert html.index('</form>') < html.index('<dialog id="dialogo-crear"')


def test_no_en_otros_formularios(cliente_admin):
    assert 'data-crear-en' not in cliente_admin.get('/pedidos/nuevo/').content.decode()


def test_la_ventana(cliente_admin):
    r = cliente_admin.get('/config/categorias/nueva/', **HTMX)
    html = r.content.decode()
    assert '<html' not in html and 'id="dialogo-crear-titulo">Nueva categoría</h2>' in html
    assert 'id="id_nueva-nombre"' in html and 'id="id_nombre"' not in html  # Con prefijo
    assert 'name="nueva-orden"' not in html  # Va al final
    assert 'HX-Request' in r['Vary']
    # Sin HTMX, la página de siempre.
    assert '<html' in cliente_admin.get('/config/categorias/nueva/').content.decode()


def test_crear_y_recargar(cliente_admin):
    sensores = Categoria.objects.get(nombre='Sensores', padre=None)
    ultimo = sensores.hijas.order_by('-orden').first().orden
    r = cliente_admin.post(
        '/config/categorias/nueva/', {'nueva-nombre': 'Ópticos', 'nueva-padre': sensores.pk}, **HTMX
    )
    assert r.status_code == 204
    evento = json.loads(r['HX-Trigger'])['bodega:creado']
    nueva = Categoria.objects.get(nombre='Ópticos')
    assert evento['catalogo'] == 'categorias' and evento['valor'] == nueva.pk
    assert evento['texto'] == 'Sensores › Ópticos'
    assert [nueva.pk, 'Sensores › Ópticos'] in [list(o) for o in evento['opciones']]
    assert nueva.orden == ultimo + 1  # Al final de sus hermanas
    r['HX-Trigger'].encode('ascii')  # Un encabezado: solo ASCII


def test_con_errores_vuelve_la_ventana(cliente_admin):
    Ubicacion.objects.create(nombre='Caja')
    r = cliente_admin.post('/inventario/ubicaciones/nueva/', {'nueva-nombre': 'Caja'}, **HTMX)
    html = r.content.decode()
    assert r.status_code == 200 and 'Hay errores en el formulario' in html
    assert 'Ya existe una con ese nombre en el mismo lugar.' in html
    assert Ubicacion.objects.count() == 1


def test_editar_no_es_al_vuelo(cliente_admin):
    caja = Ubicacion.objects.create(nombre='Caja')
    r = cliente_admin.post(
        f'/inventario/ubicaciones/{caja.pk}/', {'nombre': 'Caja 2', 'orden': 0}, **HTMX
    )
    assert r.status_code == 302


def test_nueva_en_config_tambien_va_al_final(cliente_admin):
    cliente_admin.post('/config/categorias/nueva/', {'nombre': 'Robótica', 'orden': ''})
    raiz = list(Categoria.objects.filter(padre=None).values_list('nombre', flat=True))
    assert raiz[-1] == 'Robótica'


def test_exige_sesion(client):
    r = client.post('/config/categorias/nueva/', {'nueva-nombre': 'X'}, **HTMX)
    assert r.status_code in (302, 403) and not Categoria.objects.filter(nombre='X').exists()
