"""Iteración 11, paso 3: categorías, ubicaciones y tiendas en Config (D-054)."""

import pytest

from compras.models import Pedido, Tienda
from inventario.models import AjusteInventario, Categoria, Componente, Existencia, Ubicacion

pytestmark = pytest.mark.django_db


@pytest.fixture
def caja():
    estante = Ubicacion.objects.create(nombre='Estante')
    return Ubicacion.objects.create(nombre='Caja', padre=estante)


def test_config_enlaza_sus_paginas(cliente_admin):
    html = cliente_admin.get('/config/').content.decode()
    for url in ('/config/categorias/', '/config/ubicaciones/', '/config/tiendas/'):
        assert f'href="{url}"' in html
    assert 'admin/inventario' not in html


@pytest.mark.parametrize('url', ['/config/categorias/', '/config/ubicaciones/', '/config/tiendas/'])
def test_paginas_con_config_marcado(cliente_admin, url):
    html = cliente_admin.get(url).content.decode()
    assert '<a class="nav-link active" href="/config/"' in html


def test_arbol_anidado_con_lo_que_tiene(cliente_admin, caja):
    c = Componente.objects.create(nombre='ESP32', categoria=Categoria.objects.first())
    Existencia.objects.create(componente=c, ubicacion=caja, cantidad=2)
    html = cliente_admin.get('/config/ubicaciones/').content.decode()
    estante = html.index('id="nodo-' + str(caja.padre_id) + '"')
    assert estante < html.index(f'id="nodo-{caja.pk}"')
    # Paso 4: la sangría de la plantilla cambió; se compara sin espacios.
    assert 'Caja</span><spanclass="smalltext-body-secondary">1componente' in ''.join(html.split())
    # R2, D-083: en Config solo se ordena; agregar dentro está en la página de la ubicación.
    assert (
        '?padre=' not in html and 'href="/inventario/ubicaciones/">Inventario › Ubicaciones' in html
    )
    pagina = cliente_admin.get(f'/inventario/ubicaciones/{caja.pk}/').content.decode()
    assert f'href="/inventario/ubicaciones/nueva/?padre={caja.pk}"' in pagina


def test_crear_dentro_de_otra(cliente_admin, caja):
    url = f'/inventario/ubicaciones/nueva/?padre={caja.pk}'
    assert f'<option value="{caja.pk}" selected>' in cliente_admin.get(url).content.decode()
    r = cliente_admin.post(url, {'nombre': 'Cajón 1', 'padre': caja.pk, 'orden': 0})
    nueva = Ubicacion.objects.get(nombre='Cajón 1')
    assert r.status_code == 302 and r.url == f'/inventario/ubicaciones/#nodo-{nueva.pk}'
    assert nueva.ruta == 'Estante › Caja › Cajón 1'


def test_nombre_repetido_entre_hermanas(cliente_admin, caja):
    r = cliente_admin.post(
        '/inventario/ubicaciones/nueva/', {'nombre': 'Caja', 'padre': caja.padre_id, 'orden': 0}
    )
    assert r.status_code == 200 and 'Ya existe una con ese nombre en el mismo lugar.' in (
        r.content.decode()
    )


def test_mover_y_no_dentro_de_si_misma(cliente_admin, caja):
    estante = caja.padre
    html = cliente_admin.get(f'/inventario/ubicaciones/{estante.pk}/').content.decode()
    # Ni ella ni lo que tiene dentro se ofrecen como lugar.
    assert f'<option value="{caja.pk}"' not in html and f'<option value="{estante.pk}"' not in html
    r = cliente_admin.post(
        f'/inventario/ubicaciones/{estante.pk}/',
        {'nombre': 'Estante', 'padre': caja.pk, 'orden': 0},
    )
    assert r.status_code == 200
    estante.refresh_from_db()
    assert estante.padre is None
    # Mover la caja al primer nivel.
    cliente_admin.post(
        f'/inventario/ubicaciones/{caja.pk}/', {'nombre': 'Caja', 'padre': '', 'orden': 0}
    )
    caja.refresh_from_db()
    assert caja.padre is None


def test_quitar_solo_lo_vacio(cliente_admin, caja):
    estante = caja.padre
    # Con una ubicación dentro, no.
    html = cliente_admin.get(f'/inventario/ubicaciones/{estante.pk}/quitar/').content.decode()
    assert 'no se puede quitar' in html and '1 ubicación' in html
    assert cliente_admin.post(f'/inventario/ubicaciones/{estante.pk}/quitar/').status_code == 200
    assert Ubicacion.objects.filter(pk=estante.pk).exists()
    # Con existencias y ajustes, tampoco: dice cuántos.
    c = Componente.objects.create(nombre='ESP32', categoria=Categoria.objects.first())
    Existencia.objects.create(componente=c, ubicacion=caja, cantidad=0)
    AjusteInventario.objects.create(
        componente=c, ubicacion=caja, estado='nuevo', diferencia=-1, motivo='perdido'
    )
    html = cliente_admin.get(f'/inventario/ubicaciones/{caja.pk}/quitar/').content.decode()
    assert '1 ajuste de inventario' in html
    assert '1 existencia' in html
    # Vacía, sí.
    vacia = Ubicacion.objects.create(nombre='Vacía')
    assert cliente_admin.post(f'/inventario/ubicaciones/{vacia.pk}/quitar/').status_code == 302
    assert not Ubicacion.objects.filter(pk=vacia.pk).exists()


def test_categoria_con_componentes(cliente_admin):
    cat = Categoria.objects.create(nombre='Sensores raros')
    Componente.objects.create(nombre='X', categoria=cat)
    html = cliente_admin.get(f'/config/categorias/{cat.pk}/quitar/').content.decode()
    assert '1 componente' in html and 'no se puede quitar' in html


def test_tiendas(cliente_admin):
    r = cliente_admin.post('/config/tiendas/nueva/', {'nombre': 'Afel', 'sitio_web': 'afel.cl'})
    tienda = Tienda.objects.get(nombre='Afel')
    assert r.status_code == 302 and tienda.sitio_web == 'https://afel.cl'
    Pedido.objects.create(tienda=tienda)
    html = cliente_admin.get(f'/config/tiendas/{tienda.pk}/quitar/').content.decode()
    assert '1 pedido' in html
    cliente_admin.post(f'/config/tiendas/{tienda.pk}/quitar/')
    assert Tienda.objects.filter(pk=tienda.pk).exists()


def test_quitar_pide_post(cliente_admin):
    vacia = Ubicacion.objects.create(nombre='Vacía')
    cliente_admin.get(f'/inventario/ubicaciones/{vacia.pk}/quitar/')
    assert Ubicacion.objects.filter(pk=vacia.pk).exists()


@pytest.mark.parametrize(
    'url', ['/config/categorias/', '/inventario/ubicaciones/nueva/', '/config/tiendas/']
)
def test_exigen_sesion(client, url):
    assert client.get(url).status_code == 302


def test_consultas_del_arbol(cliente_admin, django_assert_max_num_queries):
    # Las 85 categorías iniciales con sus componentes: una consulta para todo el árbol.
    with django_assert_max_num_queries(4):
        cliente_admin.get('/config/categorias/')
