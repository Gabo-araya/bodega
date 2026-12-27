"""Iteración 17: el inicio con el uso real (D-085, D-086)."""

import pytest

from compras.models import PorComprar
from core.inicio import LIMITE, resumen
from inventario.models import Categoria, Componente, Existencia, Ubicacion
from proyectos.models import EstadoProyecto, Material, Proyecto
from proyectos.servicios import lista_de_compras

pytestmark = pytest.mark.django_db


def proyecto(nombre, estado=EstadoProyecto.IDEA):
    return Proyecto.objects.create(nombre=nombre, estado=estado)


@pytest.fixture
def led():
    c = Componente.objects.create(nombre='LED', categoria=Categoria.objects.first())
    Existencia.objects.create(
        componente=c, ubicacion=Ubicacion.objects.create(nombre='Caja'), cantidad=1
    )
    return c


def test_por_comprar_cuenta_la_lista_de_compras(led):
    """D-085: también lo que falta para los proyectos, no solo lo anotado."""
    otro = Componente.objects.create(nombre='Relé', categoria=led.categoria)
    PorComprar.objects.create(componente=otro, cantidad=1)
    Material.objects.create(proyecto=proyecto('Luz'), componente=led, cantidad=4)
    assert resumen()['cifras']['por_comprar'] == len(lista_de_compras()) == 2


def test_proyectos_en_curso_primero_y_sin_abandonados():
    proyecto('Andando', EstadoProyecto.EN_CURSO)
    proyecto('Listo', EstadoProyecto.FUNCIONANDO)
    proyecto('Nueva')
    proyecto('Botado', EstadoProyecto.ABANDONADO)
    assert [p.nombre for p in resumen()['proyectos']['lista']] == ['Andando', 'Nueva', 'Listo']


def test_idea_sin_materiales_lo_dice(cliente_admin):
    idea = proyecto('Sin nada')
    listo = proyecto('Listo', EstadoProyecto.FUNCIONANDO)
    html = cliente_admin.get('/').content.decode()
    assert f'href="/proyectos/{idea.pk}/materiales/editar/"' in html
    assert f'href="/proyectos/{listo.pk}/materiales/editar/"' not in html  # Ya funciona
    # Antes decía que lo que faltaba estaba en la lista de compras, y no había nada.
    assert 'Se pueden armar ahora' not in html


def test_idea_con_faltantes_remite_a_la_lista_de_compras(cliente_admin, led):
    p = proyecto('Matriz')
    Material.objects.create(proyecto=p, componente=led, cantidad=4)
    html = cliente_admin.get('/').content.decode()
    assert 'les falta alguno' in html and 'href="/por-comprar/lista/"' in html
    assert f'href="/proyectos/{p.pk}/materiales/editar/"' not in html


def test_armables_con_limite(cliente_admin, led):
    for i in range(LIMITE + 1):
        Material.objects.create(proyecto=proyecto(f'P{i}'), componente=led, cantidad=1)
    armables = resumen()['armables']
    assert len(armables['lista']) == LIMITE and armables['hay_mas']
    assert 'href="/proyectos/?armar=ahora"' in cliente_admin.get('/').content.decode()


def test_anotar_desde_el_inicio(cliente_admin):
    p = proyecto('Riego')
    html = cliente_admin.get('/').content.decode()
    assert f'href="/proyectos/{p.pk}/bitacora/#titulo-rapida"' in html
    assert '<a href="/bitacora/nueva/">' in html  # «+ Nuevo»


def test_elegir_proyecto_para_anotar(cliente_admin):
    viejo = proyecto('Botado', EstadoProyecto.ABANDONADO)
    andando = proyecto('Andando', EstadoProyecto.EN_CURSO)
    html = cliente_admin.get('/bitacora/nueva/').content.decode()
    # También los abandonados (se puede anotar por qué), al final.
    assert html.index(f'/proyectos/{andando.pk}/bitacora/') < html.index(
        f'/proyectos/{viejo.pk}/bitacora/'
    )


def test_elegir_sin_proyectos(cliente_admin):
    assert 'href="/proyectos/nuevo/"' in cliente_admin.get('/bitacora/nueva/').content.decode()


def test_elegir_exige_sesion_y_solo_get(client, cliente_admin):
    assert cliente_admin.post('/bitacora/nueva/').status_code == 405
    client.logout()
    assert client.get('/bitacora/nueva/').status_code == 302


def test_consultas_no_crecen(cliente_admin, led, django_assert_max_num_queries):
    for i in range(20):
        Material.objects.create(proyecto=proyecto(f'P{i}'), componente=led, cantidad=1)
    with django_assert_max_num_queries(16):
        cliente_admin.get('/')
