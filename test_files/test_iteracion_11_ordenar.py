"""Iteración 11, paso 4: ordenar arrastrando, con subir y bajar (D-055)."""

import pytest

from inventario.config import reordenar
from inventario.models import Categoria, Componente, Ubicacion
from proyectos.models import Objetivo, Proyecto

pytestmark = pytest.mark.django_db

HTMX = {'HTTP_HX_REQUEST': 'true'}


@pytest.fixture
def cajas():
    estante = Ubicacion.objects.create(nombre='Estante')
    hijas = [Ubicacion.objects.create(nombre=n, padre=estante) for n in ('A', 'B', 'C')]
    return estante, hijas


def nombres(padre):
    return list(Ubicacion.objects.filter(padre=padre).values_list('nombre', flat=True))


def test_guardar_al_soltar(cliente_admin, cajas):
    estante, (a, b, c) = cajas
    r = cliente_admin.post(
        '/config/ubicaciones/ordenar/', {'orden': f'{c.pk},{a.pk},{b.pk}', 'movido': c.pk}, **HTMX
    )
    assert nombres(estante) == ['C', 'A', 'B']
    assert r.content.decode() == (
        'Se guardó el orden: «C» quedó en el lugar 1 de 3 dentro de «Estante».'
    )
    # El árbol los muestra así (la consulta con agregados necesita su order_by).
    html = cliente_admin.get('/config/ubicaciones/').content.decode()
    assert html.index('data-nombre="C"') < html.index('data-nombre="A"')


@pytest.mark.parametrize(
    'orden',
    [
        'x',
        '',
        'faltan',  # Solo algunas hermanas
        'mezcla',  # Hermanas con un nodo de otro lugar
        'repetidas',
    ],
)
def test_rechaza_lo_que_no_son_las_hermanas(cliente_admin, cajas, orden):
    estante, (a, b, c) = cajas
    valor = {
        'faltan': f'{a.pk},{b.pk}',
        'mezcla': f'{a.pk},{b.pk},{c.pk},{estante.pk}',
        'repetidas': f'{a.pk},{a.pk},{b.pk},{c.pk}',
    }.get(orden, orden)
    r = cliente_admin.post('/config/ubicaciones/ordenar/', {'orden': valor}, **HTMX)
    assert 'No se guardó el orden' in r.content.decode()
    assert nombres(estante) == ['A', 'B', 'C']


def test_primer_nivel_y_sin_htmx(cliente_admin):
    raiz = list(Categoria.objects.filter(padre=None).values_list('pk', flat=True))
    raiz.reverse()
    r = cliente_admin.post('/config/categorias/ordenar/', {'orden': ','.join(map(str, raiz))})
    assert r.status_code == 302 and r.url == '/config/categorias/'
    assert list(Categoria.objects.filter(padre=None).values_list('pk', flat=True)) == raiz


def test_reordenar_solo_toca_esas_hermanas(cajas):
    estante, (a, b, c) = cajas
    otra = Ubicacion.objects.create(nombre='Otra', orden=7)
    assert reordenar(Ubicacion, [b.pk, c.pk, a.pk]) == estante
    otra.refresh_from_db()
    assert otra.orden == 7


def test_ordenar_pide_post_y_sesion(client, cliente_admin):
    assert cliente_admin.get('/config/ubicaciones/ordenar/').status_code == 405
    assert client.post('/config/ubicaciones/ordenar/', {'orden': '1'}).status_code in (302, 403)


def test_el_arbol_trae_asa_y_botones(cliente_admin, cajas):
    html = cliente_admin.get('/config/ubicaciones/').content.decode()
    assert 'data-ordenable="arbol" data-url="/config/ubicaciones/ordenar/"' in html
    assert '<span class="visually-hidden">Subir A</span>' in html
    assert '<span class="visually-hidden">Bajar A</span>' in html
    assert 'class="asa" aria-hidden="true"' in html
    assert '{#' not in html  # Ningún comentario de plantilla a la vista


def test_filas_ordenables(cliente_admin):
    c = Componente.objects.create(nombre='ESP32', categoria=Categoria.objects.first())
    c.especificaciones.create(nombre='Voltaje', valor='3,3')
    html = cliente_admin.get(f'/inventario/{c.pk}/editar/').content.decode()
    assert '<fieldset id="especificaciones" tabindex="-1" class="mb-4" data-ordenable="filas">' in (
        html
    )
    assert 'name="especificaciones-0-orden"' in html
    # Solo las filas guardadas se arrastran; las nuevas van al final.
    assert html.count('data-ordenable-item') == 1
    # Los pedidos no se ordenan.
    assert 'data-ordenable' not in cliente_admin.get('/pedidos/nuevo/').content.decode()


def _datos_especificaciones(c, filas):
    datos = {
        'nombre': c.nombre,
        'categoria': c.categoria_id,
        'activo': 'on',
        'especificaciones-TOTAL_FORMS': len(filas),
        'especificaciones-INITIAL_FORMS': sum(1 for f in filas if 'id' in f),
    }
    for prefijo in ('existencias', 'enlaces'):
        datos[f'{prefijo}-TOTAL_FORMS'] = datos[f'{prefijo}-INITIAL_FORMS'] = 0
    for i, fila in enumerate(filas):
        datos.update({f'especificaciones-{i}-{k}': v for k, v in fila.items()})
    return datos


def test_el_orden_de_las_filas_se_guarda_con_el_formulario(cliente_admin):
    c = Componente.objects.create(nombre='ESP32', categoria=Categoria.objects.first())
    v = c.especificaciones.create(nombre='Voltaje', valor='3,3')
    f = c.especificaciones.create(nombre='Flash', valor='4')
    filas = [
        {'id': v.pk, 'nombre': 'Voltaje', 'valor': '3,3', 'orden': 0},
        {'id': f.pk, 'nombre': 'Flash', 'valor': '4', 'orden': 1},
        {'nombre': 'RAM', 'valor': '400', 'orden': ''},  # Nueva, sin orden: al final
    ]
    r = cliente_admin.post(f'/inventario/{c.pk}/editar/', _datos_especificaciones(c, filas))
    assert r.status_code == 302
    assert [e.nombre for e in c.especificaciones.all()] == ['Voltaje', 'Flash', 'RAM']


def test_objetivo_nuevo_va_al_final():
    # ConOrden, ahora en core.filas y común a objetivos, tareas y especificaciones.
    from proyectos.formularios import FormularioObjetivo

    p = Proyecto.objects.create(nombre='Riego')
    Objetivo.objects.create(proyecto=p, texto='Uno', orden=4)
    formulario = FormularioObjetivo({'texto': 'Dos', 'estado': 'pendiente', 'orden': ''})
    formulario.instance.proyecto = p
    assert formulario.is_valid()
    assert formulario.save().orden == 5
