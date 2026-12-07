"""R2, D-083: las ubicaciones se manejan en Inventario › Ubicaciones; en Config solo se ordenan."""

import pytest

from inventario.models import Categoria, Componente, Existencia, Ubicacion

pytestmark = pytest.mark.django_db


@pytest.fixture
def caja():
    return Ubicacion.objects.create(nombre='Caja', padre=Ubicacion.objects.create(nombre='Estante'))


@pytest.mark.parametrize(
    ('vieja', 'nueva'),
    [
        ('/config/ubicaciones/nueva/?padre={pk}', '/inventario/ubicaciones/nueva/?padre={pk}'),
        ('/config/ubicaciones/{pk}/', '/inventario/ubicaciones/{pk}/'),
        ('/config/ubicaciones/{pk}/quitar/', '/inventario/ubicaciones/{pk}/quitar/'),
        (
            '/config/ubicaciones/{pk}/adjuntos/nuevo/',
            '/inventario/ubicaciones/{pk}/adjuntos/nuevo/',
        ),
    ],
)
def test_las_direcciones_viejas_llevan_a_las_nuevas(cliente_admin, caja, vieja, nueva):
    r = cliente_admin.get(vieja.format(pk=caja.pk))
    assert r.status_code == 301 and r.url == nueva.format(pk=caja.pk)


def test_config_solo_ordena(cliente_admin, caja):
    html = cliente_admin.get('/config/ubicaciones/').content.decode()
    assert '<h1 class="h3 mb-0">Ordenar ubicaciones</h1>' in html
    assert 'Nueva ubicación' not in html and '/quitar/' not in html and '?padre=' not in html
    assert 'data-ordenable="arbol"' in html
    # Sin JavaScript se ordena editando el número: su página, volviendo al árbol.
    assert (
        f'href="/inventario/ubicaciones/{caja.pk}/?volver=/config/ubicaciones/" data-sin-js>'
    ) in html


def test_las_categorias_siguen_enteras_en_config(cliente_admin):
    html = cliente_admin.get('/config/categorias/').content.decode()
    assert 'Nueva categoría' in html and '/quitar/' in html and '?padre=' in html


def test_su_pagina_es_del_inventario(cliente_admin, caja):
    assert caja.get_absolute_url() == f'/inventario/ubicaciones/{caja.pk}/'
    html = cliente_admin.get(caja.get_absolute_url()).content.decode()
    assert 'Otras acciones' in html
    assert f'href="/inventario/ubicaciones/nueva/?padre={caja.pk}"' in html
    assert f'href="/inventario/ubicaciones/{caja.pk}/quitar/"' in html
    assert f'/inventario/ubicaciones/{caja.pk}/adjuntos/nuevo/' in html  # Agregar foto


def test_quitar_vuelve_a_la_pestana(cliente_admin, caja):
    r = cliente_admin.post(f'/inventario/ubicaciones/{caja.pk}/quitar/')
    assert r.status_code == 302 and r.url == '/inventario/ubicaciones/'
    assert not Ubicacion.objects.filter(pk=caja.pk).exists()


def test_quitar_una_que_se_usa_dice_que_la_usa(cliente_admin, caja):
    c = Componente.objects.create(nombre='ESP32', categoria=Categoria.objects.first())
    Existencia.objects.create(componente=c, ubicacion=caja, cantidad=1)
    html = cliente_admin.get(f'/inventario/ubicaciones/{caja.pk}/quitar/').content.decode()
    assert 'existencia' in html and 'href="/inventario/ubicaciones/"' in html


def test_ordenar_sin_javascript_vuelve_al_arbol(cliente_admin, caja):
    r = cliente_admin.post('/config/ubicaciones/ordenar/', {'orden': str(caja.padre_id)})
    assert r.status_code == 302 and r.url == '/config/ubicaciones/'


def test_crear_al_vuelo_usa_la_ruta_nueva(cliente_admin):
    html = cliente_admin.get('/inventario/nuevo/').content.decode()
    assert 'href="/inventario/ubicaciones/nueva/"' in html


def test_el_menu_marca_inventario(cliente_admin, caja):
    html = cliente_admin.get(caja.get_absolute_url()).content.decode()
    assert 'href="/inventario/" aria-current="page"' in html


def test_titulos_de_la_pestana_dicen_inventario(cliente_admin, caja):
    for url in (
        f'/inventario/ubicaciones/{caja.pk}/',
        f'/inventario/ubicaciones/{caja.pk}/quitar/',
    ):
        assert '· Inventario · Bodega</title>' in cliente_admin.get(url).content.decode()
    assert (
        '· Config · Bodega</title>'
        in cliente_admin.get('/config/categorias/nueva/').content.decode()
    )


def test_titulo_y_migas_del_arbol(cliente_admin):
    html = cliente_admin.get('/config/ubicaciones/').content.decode()
    assert '<title>Ordenar ubicaciones · Config · Bodega</title>' in html
    assert 'aria-current="page">Ordenar ubicaciones<' in html
