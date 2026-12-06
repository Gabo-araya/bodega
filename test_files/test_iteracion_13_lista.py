"""Iteración 13: pedidos del usuario durante el paso 3, en la lista y la ficha del inventario."""

import pytest

from inventario.models import Categoria, Componente, Existencia, Ubicacion

pytestmark = pytest.mark.django_db


@pytest.fixture
def esp():
    c = Componente.objects.create(nombre='ESP32', categoria=Categoria.objects.first())
    c.especificaciones.create(nombre='Voltaje', valor='3,3', unidad='V', orden=0)
    c.especificaciones.create(nombre='Flash', valor='4', unidad='MB', orden=1)
    caja = Ubicacion.objects.create(nombre='Caja')
    Existencia.objects.create(componente=c, ubicacion=caja, cantidad=1)
    return c, caja


def test_la_lista_muestra_las_especificaciones(cliente_admin, esp):
    _, caja = esp
    html = cliente_admin.get('/inventario/', {'ubicacion': caja.pk}).content.decode()
    assert 'Especificaciones: </span>Voltaje: 3,3 V · Flash: 4 MB</p>' in html


def test_la_ubicacion_de_la_ficha_lleva_a_lo_que_hay_ahi(cliente_admin, esp):
    c, caja = esp
    html = cliente_admin.get(f'/inventario/{c.pk}/').content.decode()
    assert f'href="/inventario/?ubicacion={caja.pk}">Caja<span class="visually-hidden">' in html


def test_en_una_ubicacion_muestra_cuantos_hay_ahi_de_cuantos(cliente_admin, esp):
    """D-070: «10 de 20»: los de la ubicación (con lo de adentro) de los del total."""
    c, caja = esp  # 1 en la caja
    cajon = Ubicacion.objects.create(nombre='Cajón', padre=caja)
    Existencia.objects.create(componente=c, ubicacion=cajon, cantidad=2)
    Existencia.objects.create(
        componente=c, ubicacion=Ubicacion.objects.create(nombre='Otra'), cantidad=7
    )
    html = cliente_admin.get('/inventario/', {'ubicacion': caja.pk}).content.decode()
    assert '<th scope="col">En esta ubicación</th>' in html
    assert '3 de 10<span class="visually-hidden"> en total</span>' in html
    assert '10 disponibles' in html
    sin_filtro = cliente_admin.get('/inventario/').content.decode()
    assert '<th scope="col">Disponible</th>' in sin_filtro and ' de 10<' not in sin_filtro


def test_en_la_pestana_ubicaciones_el_nombre_lleva_a_lo_que_hay(cliente_admin, esp):
    _, caja = esp
    html = cliente_admin.get('/inventario/ubicaciones/').content.decode()
    assert (
        f'href="/inventario/?ubicacion={caja.pk}">Caja<span class="visually-hidden">'
        ': ver qué hay</span></a>'
    ) in html
    assert '<i class="bi bi-pencil" aria-hidden="true"></i> Editar' in html
    assert 'Ver qué hay<' not in html


def test_en_el_inventario_donde_enlaza_y_editar_es_un_boton_al_final(cliente_admin, esp):
    c, caja = esp
    html = cliente_admin.get('/inventario/').content.decode()
    assert (
        f'href="/inventario/?ubicacion={caja.pk}">Caja<span class="visually-hidden">'
        ': ver qué hay</span></a>: 1</div>'
    ) in html
    assert 'd-sm-table-cell"><span class="visually-hidden">Acciones</span></th>' in html
    assert (
        '<td class="text-end d-none d-sm-table-cell">'
        '<a class="btn btn-outline-secondary btn-sm text-nowrap" '
        f'href="/inventario/{c.pk}/editar/" aria-label="Editar ESP32"><i class="bi bi-pencil"'
    ) in html


def test_el_visor_ofrece_la_estrella_donde_la_hay(cliente_admin, esp):
    """Iteración 13: el enlace al visor dice qué formulario de estrella usar."""
    from test_iteracion_12_estrella import png

    from archivos.servicios import crear_adjunto

    c, _ = esp
    foto = crear_adjunto(png(), componente=c, titulo='Foto', texto_alternativo='x')
    html = cliente_admin.get(f'/inventario/{c.pk}/').content.decode()
    assert f'data-visor-estrella="estrella-{foto.pk}"' in html
    assert f'id="estrella-{foto.pk}"' in html
    assert 'data-visor-estrella hidden>' in html  # El botón del visor, oculto hasta abrirlo
    # Un pedido no tiene estrella: su visor no la ofrece.
    assert html.count('data-visor-estrella=') == 1


def test_agregar_componente_desde_una_ubicacion_la_preselecciona(cliente_admin, esp):
    _, caja = esp
    lista = cliente_admin.get('/inventario/', {'ubicacion': caja.pk}).content.decode()
    assert (
        'id="agregar-componente" class="btn btn-primary btn-sm" '
        f'href="/inventario/nuevo/?ubicacion={caja.pk}"' in lista
    )
    # Con HTMX, el botón sigue al filtro (fuera de banda).
    htmx = cliente_admin.get('/inventario/', {'ubicacion': caja.pk}, HTTP_HX_REQUEST='true')
    assert f'?ubicacion={caja.pk}" hx-swap-oob="true"' in htmx.content.decode()

    html = cliente_admin.get('/inventario/nuevo/', {'ubicacion': caja.pk}).content.decode()
    assert f'<option value="{caja.pk}" selected>Caja</option>' in html
    assert f'href="/inventario/?ubicacion={caja.pk}"' in html  # Cancelar vuelve a la lista

    # Sin cantidad, la fila propuesta no se guarda; con cantidad, sí.
    from inventario.models import Componente

    datos = {
        'nombre': 'Relé',
        'categoria': Categoria.objects.first().pk,
        'existencias-TOTAL_FORMS': '1',
        'existencias-INITIAL_FORMS': '0',
        'existencias-0-ubicacion': caja.pk,
        'existencias-0-estado': 'nuevo',
        'existencias-0-cantidad': '4',
    }
    for prefijo in ('especificaciones', 'enlaces'):
        datos |= {f'{prefijo}-TOTAL_FORMS': '0', f'{prefijo}-INITIAL_FORMS': '0'}
    r = cliente_admin.post(f'/inventario/nuevo/?ubicacion={caja.pk}', datos)
    assert r.status_code == 302, r.content.decode()[-3000:]
    assert Componente.objects.get(nombre='Relé').existencias.get().ubicacion == caja


@pytest.mark.parametrize('valor', ['99999', 'x', ''])
def test_una_ubicacion_que_no_existe_se_ignora(cliente_admin, esp, valor):
    _, caja = esp
    r = cliente_admin.get('/inventario/nuevo/', {'ubicacion': valor})
    assert r.status_code == 200
    assert f'<option value="{caja.pk}" selected>' not in r.content.decode()
