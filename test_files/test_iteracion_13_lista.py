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
    assert 'aria-label="Editar Caja"><i class="bi bi-pencil"' in html
    assert '<th scope="col">Acciones</th>' in html and 'Ver qué hay<' not in html


def test_en_el_inventario_donde_enlaza_y_editar_es_un_boton_al_final(cliente_admin, esp):
    c, caja = esp
    html = cliente_admin.get('/inventario/').content.decode()
    assert (
        f'href="/inventario/?ubicacion={caja.pk}">Caja<span class="visually-hidden">'
        ': ver qué hay</span></a>: 1</div>'
    ) in html
    assert '<th scope="col" class="d-none d-sm-table-cell">Acciones</th>' in html
    assert (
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


def test_la_pestana_ubicaciones_cuenta_unidades_y_distintos_con_lo_de_adentro(cliente_admin):
    """D-071: «10 componentes / 200 en total», como «ver qué hay» (con lo de adentro)."""
    categoria = Categoria.objects.first()
    caja = Ubicacion.objects.create(nombre='Caja')
    bolsa = Ubicacion.objects.create(nombre='Bolsa', padre=caja)
    for i in range(3):
        c = Componente.objects.create(nombre=f'T{i}', categoria=categoria)
        Existencia.objects.create(componente=c, ubicacion=bolsa, cantidad=20)
    Existencia.objects.create(componente=c, ubicacion=caja, cantidad=5)  # Repetido: 3 distintos
    viejo = Componente.objects.create(nombre='Viejo', categoria=categoria, activo=False)
    Existencia.objects.create(componente=viejo, ubicacion=caja, cantidad=99)  # No cuenta
    plano = ' '.join(cliente_admin.get('/inventario/ubicaciones/').content.decode().split())
    oculto = '<span class="visually-hidden"> unidades</span> en total'
    assert f'3 componentes</span> / <span class="text-nowrap">65{oculto}' in plano  # La caja
    assert f'3 componentes</span> / <span class="text-nowrap">60{oculto}' in plano  # La bolsa


@pytest.mark.parametrize(
    'url', ['/inventario/', '/inventario/ubicaciones/', '/proyectos/', '/pedidos/', '/bitacora/']
)
def test_toda_lista_con_edicion_tiene_la_columna_acciones(cliente_admin, url):
    """D-071: «Editar» va en una última columna «Acciones» en todas las listas."""
    from compras.models import Pedido, Tienda
    from proyectos.models import EntradaBitacora, Proyecto

    categoria = Categoria.objects.first()
    Componente.objects.create(nombre='C', categoria=categoria)
    Ubicacion.objects.create(nombre='U')
    p = Proyecto.objects.create(nombre='P')
    EntradaBitacora.objects.create(proyecto=p, texto='E')
    Pedido.objects.create(tienda=Tienda.objects.first())
    html = cliente_admin.get(url).content.decode()
    cabecera = html[html.index('<thead>') : html.index('</thead>')]
    assert 'Acciones' in cabecera.split('<th')[-1]  # La última columna
    assert 'aria-label="Editar ' in html


def test_el_inventario_filtrado_muestra_la_ubicacion_arriba(cliente_admin):
    """R1: ruta, descripción, las de adentro y sus acciones; sin filtro, nada."""
    estante = Ubicacion.objects.create(nombre='Estante')
    caja = Ubicacion.objects.create(nombre='Caja', padre=estante, descripcion='Tapa azul')
    Ubicacion.objects.create(nombre='Bolsa', padre=caja)
    html = cliente_admin.get('/inventario/', {'ubicacion': caja.pk}).content.decode()
    assert 'id="ubicacion-titulo"' in html and 'Tapa azul' in html
    assert f'<a href="/inventario/?ubicacion={estante.pk}">Estante</a> ›' in html
    assert '>Bolsa</a>' in html
    assert f'href="/inventario/ubicaciones/{caja.pk}/adjuntos/nuevo/"' in html
    assert 'aria-label="Editar Caja"' in html
    # Con HTMX también: va dentro de los resultados.
    htmx = cliente_admin.get('/inventario/', {'ubicacion': caja.pk}, HTTP_HX_REQUEST='true')
    assert 'id="ubicacion-titulo"' in htmx.content.decode()
    assert 'id="ubicacion-titulo"' not in cliente_admin.get('/inventario/').content.decode()


def test_clonar_parte_con_las_ubicaciones_del_original(cliente_admin, esp):
    """Pedido del usuario: la copia ya trae sus ubicaciones elegidas, sin cantidad."""
    c, caja = esp  # Ya en la caja
    otra = Ubicacion.objects.create(nombre='Otra')
    Existencia.objects.create(componente=c, ubicacion=otra, cantidad=2, estado='usado')
    Existencia.objects.create(componente=c, ubicacion=caja, cantidad=1, estado='dañado')
    html = cliente_admin.get('/inventario/nuevo/', {'desde': c.pk}).content.decode()
    assert f'<option value="{caja.pk}" selected>Caja</option>' in html
    assert f'<option value="{otra.pk}" selected>Otra</option>' in html
    assert html.count(' selected>Caja</option>') == 1  # Sin repetir la caja
    assert 'name="existencias-0-cantidad" value="1"' not in html  # Sin copiar cantidades


def test_atras_no_muestra_una_lista_vieja(cliente_admin):
    """Una ubicación recién creada no aparecía al volver: HTMX ya no guarda copias de las
    páginas y listas.js recarga la que el navegador congeló (bfcache)."""
    from pathlib import Path

    html = cliente_admin.get('/inventario/ubicaciones/').content.decode()
    assert '"historyCacheSize": 0, "refreshOnHistoryMiss": true' in html
    js = (Path(__file__).resolve().parent.parent / 'static/js/listas.js').read_text()
    assert "addEventListener('pageshow'" in js and 'evento.persisted' in js


def test_las_pantallas_de_edicion_tienen_los_botones_arriba_y_abajo(cliente_admin, esp):
    """Pedido del usuario: Guardar (y «seguir editando» donde hay filas) también arriba."""
    from test_iteracion_12_estrella import png

    from archivos.servicios import crear_adjunto
    from compras.models import Pedido, Tienda
    from proyectos.models import EntradaBitacora, Proyecto

    c, caja = esp
    p = Proyecto.objects.create(nombre='P')
    entrada = EntradaBitacora.objects.create(proyecto=p, texto='E')
    pedido = Pedido.objects.create(tienda=Tienda.objects.first())
    foto = crear_adjunto(png(), componente=c, titulo='F', texto_alternativo='x')
    con_filas = [
        f'/inventario/{c.pk}/editar/',
        '/inventario/nuevo/',
        f'/pedidos/{pedido.pk}/editar/',
        f'/proyectos/{p.pk}/objetivos/editar/',
        f'/proyectos/{p.pk}/materiales/editar/',
    ]
    simples = [
        f'/proyectos/{p.pk}/editar/',
        '/proyectos/nuevo/',
        f'/proyectos/{p.pk}/bitacora/nueva/',
        f'/proyectos/{p.pk}/bitacora/{entrada.pk}/editar/',
        f'/inventario/ubicaciones/{caja.pk}/',
        f'/config/tiendas/{Tienda.objects.first().pk}/',
        f'/por-comprar/anotar/{c.pk}/',
        f'/archivos/{foto.pk}/editar/',
    ]
    for url in con_filas + simples:
        html = cliente_admin.get(url).content.decode()
        assert html.count('</i> Guardar</button>') == 2, url
        assert html.count('Guardar y seguir editando</button>') == (2 if url in con_filas else 0), (
            url
        )
        assert html.count('>Cancelar</a>') == 2, url
