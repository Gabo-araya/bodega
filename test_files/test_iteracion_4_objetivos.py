"""Iteración 4, paso 3: objetivos y tareas (PRY-3, PRY-4)."""

import pytest

from core.filas import MAXIMO_FILAS
from proyectos.models import Objetivo, Proyecto, Tarea

pytestmark = pytest.mark.django_db


@pytest.fixture
def riego():
    return Proyecto.objects.create(nombre='Riego automático')


@pytest.fixture
def plan(riego):
    medir = Objetivo.objects.create(proyecto=riego, texto='Medir la humedad', orden=1)
    regar = Objetivo.objects.create(
        proyecto=riego, texto='Regar solo', estado='cumplido', nota_resultado='Con un relé', orden=2
    )
    Objetivo.objects.create(proyecto=riego, texto='Panel solar', estado='descartado', orden=3)
    Tarea.objects.create(
        proyecto=riego, objetivo=medir, titulo='Calibrar el sensor', estado='hecha'
    )
    Tarea.objects.create(proyecto=riego, objetivo=medir, titulo='Probar en maceta')
    Tarea.objects.create(proyecto=riego, titulo='Comprar manguera', estado='descartada')
    Tarea.objects.create(proyecto=riego, titulo='Dibujar el esquema', estado='en_curso')
    return medir, regar


def gestion(prefijo, total, iniciales=0):
    return {
        f'{prefijo}-TOTAL_FORMS': str(total),
        f'{prefijo}-INITIAL_FORMS': str(iniciales),
        f'{prefijo}-MIN_NUM_FORMS': '0',
        f'{prefijo}-MAX_NUM_FORMS': str(MAXIMO_FILAS),
    }


def test_pestana_vacia(cliente_admin, riego):
    html = cliente_admin.get(f'/proyectos/{riego.pk}/objetivos/').content.decode()
    assert 'aria-current="page">Objetivos y tareas</a>' in html
    assert 'Todavía no hay objetivos ni tareas' in html


def test_pestana_con_plan(cliente_admin, riego, plan):
    html = cliente_admin.get(f'/proyectos/{riego.pk}/objetivos/').content.decode()
    # Lo descartado no cuenta: 1 de 2 objetivos y 1 de 3 tareas.
    assert 'Objetivos cumplidos: 1 de 2 · Tareas hechas: 1 de 3.' in html
    assert (
        html.index('Medir la humedad') < html.index('Calibrar el sensor') < html.index('Regar solo')
    )
    assert 'Cómo resultó:</span> Con un relé' in html
    assert 'Tareas sin objetivo' in html
    assert html.index('Tareas sin objetivo') < html.index('Dibujar el esquema')


def test_pestana_en_consultas_acotadas(cliente_admin, riego, plan, django_assert_max_num_queries):
    with django_assert_max_num_queries(8):
        cliente_admin.get(f'/proyectos/{riego.pk}/objetivos/')


def test_formulario_ofrece_solo_objetivos_del_proyecto(cliente_admin, riego, plan):
    otro = Proyecto.objects.create(nombre='Otro')
    Objetivo.objects.create(proyecto=otro, texto='Objetivo ajeno')
    html = cliente_admin.get(f'/proyectos/{riego.pk}/objetivos/editar/').content.decode()
    assert 'Medir la humedad' in html and 'Objetivo ajeno' not in html
    assert '>Sin objetivo</option>' in html
    # Las filas nuevas traen el orden vacío: sin número, van al final.
    assert 'name="objetivos-3-orden" min="0"' in html
    assert 'name="objetivos-3-orden" value=' not in html


def test_formulario_en_consultas_acotadas(
    cliente_admin, riego, plan, django_assert_max_num_queries
):
    # Las opciones de objetivo se consultan una vez, no una por fila.
    with django_assert_max_num_queries(10):
        cliente_admin.get(f'/proyectos/{riego.pk}/objetivos/editar/')


def test_crear_con_orden_automatico(cliente_admin, riego):
    datos = {
        **gestion('objetivos', 2),
        'objetivos-0-texto': 'Medir la humedad',
        'objetivos-0-estado': 'pendiente',
        'objetivos-0-orden': '',
        'objetivos-1-texto': 'Avisar por WiFi',
        'objetivos-1-estado': 'pendiente',
        'objetivos-1-orden': '',
        **gestion('tareas', 1),
        'tareas-0-titulo': 'Soldar los pines',
        'tareas-0-objetivo': '',
        'tareas-0-estado': 'pendiente',
        'tareas-0-orden': '',
    }
    r = cliente_admin.post(f'/proyectos/{riego.pk}/objetivos/editar/', datos)
    assert r['Location'] == f'/proyectos/{riego.pk}/objetivos/'
    assert list(riego.objetivos.values_list('texto', 'orden')) == [
        ('Medir la humedad', 0),
        ('Avisar por WiFi', 1),
    ]
    assert riego.tareas.get().objetivo is None


def test_seguir_editando(cliente_admin, riego):
    datos = {**gestion('objetivos', 0), **gestion('tareas', 0), 'seguir': '1'}
    r = cliente_admin.post(f'/proyectos/{riego.pk}/objetivos/editar/', datos)
    assert r['Location'] == f'/proyectos/{riego.pk}/objetivos/editar/'


def test_objetivo_ajeno_se_rechaza(cliente_admin, riego):
    ajeno = Objetivo.objects.create(proyecto=Proyecto.objects.create(nombre='B'), texto='Ajeno')
    datos = {
        **gestion('objetivos', 0),
        **gestion('tareas', 1),
        'tareas-0-titulo': 'Colgarse',
        'tareas-0-objetivo': str(ajeno.pk),
        'tareas-0-estado': 'pendiente',
    }
    html = cliente_admin.post(f'/proyectos/{riego.pk}/objetivos/editar/', datos).content.decode()
    assert 'href="#tareas"' in html
    assert not Tarea.objects.exists()


def test_quitar_objetivo_y_ligarle_una_tarea_en_el_mismo_envio(cliente_admin, riego, plan):
    """Las tareas se guardan antes: el borrado las deja sin objetivo, sin romper nada."""
    medir, regar = plan
    objetivos = list(riego.objetivos.all())
    tareas = list(riego.tareas.all())
    datos = {**gestion('objetivos', len(objetivos), len(objetivos))}
    for i, o in enumerate(objetivos):
        datos |= {
            f'objetivos-{i}-id': str(o.pk),
            f'objetivos-{i}-texto': o.texto,
            f'objetivos-{i}-estado': o.estado,
            f'objetivos-{i}-orden': str(o.orden),
        }
        if o == medir:
            datos[f'objetivos-{i}-DELETE'] = 'on'
    datos |= gestion('tareas', len(tareas), len(tareas))
    for i, t in enumerate(tareas):
        datos |= {
            f'tareas-{i}-id': str(t.pk),
            f'tareas-{i}-titulo': t.titulo,
            f'tareas-{i}-objetivo': str(medir.pk),  # Todas al objetivo que se quita
            f'tareas-{i}-estado': t.estado,
            f'tareas-{i}-orden': str(t.orden),
        }
    r = cliente_admin.post(f'/proyectos/{riego.pk}/objetivos/editar/', datos)
    assert r.status_code == 302
    assert not Objetivo.objects.filter(pk=medir.pk).exists()
    assert Tarea.objects.filter(objetivo__isnull=True).count() == 4
