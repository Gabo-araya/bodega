"""Iteración 8, paso 5: citas en la bitácora (BIT-4, D-040)."""

import pytest

from inventario.models import Categoria, Componente
from proyectos.models import EntradaBitacora, Material, Objetivo, Proyecto, Tarea

pytestmark = pytest.mark.django_db


@pytest.fixture
def riego():
    p = Proyecto.objects.create(nombre='Riego')
    categoria = Categoria.objects.first()
    esp = Componente.objects.create(nombre='ESP32-C3', categoria=categoria)
    Material.objects.create(proyecto=p, componente=esp, cantidad=1)
    objetivo = Objetivo.objects.create(proyecto=p, texto='Regar solo')
    tarea = Tarea.objects.create(proyecto=p, titulo='Soldar el relé', objetivo=objetivo)
    # De otro proyecto: no se puede citar desde Riego.
    otro = Proyecto.objects.create(nombre='Otro')
    ajeno = Componente.objects.create(nombre='Ajeno', categoria=categoria)
    Material.objects.create(proyecto=otro, componente=ajeno, cantidad=1)
    return {
        'p': p, 'esp': esp, 'objetivo': objetivo, 'tarea': tarea, 'ajeno': ajeno,
        'tarea_ajena': Tarea.objects.create(proyecto=otro, titulo='Ajena'),
    }  # fmt: skip


def datos(**citas):
    return {'fecha': '2026-12-05T10:00', 'tipo': 'avance', 'texto': 'Funcionó'} | citas


def test_formulario_ofrece_solo_lo_del_proyecto(cliente_admin, riego):
    html = cliente_admin.get(f'/proyectos/{riego["p"].pk}/bitacora/nueva/').content.decode()
    assert '<legend class="h5">Lo que cita</legend>' in html
    assert 'ESP32-C3' in html and 'Regar solo' in html and 'Soldar el relé' in html
    assert 'Ajeno' not in html and 'Ajena' not in html
    assert 'class="form-check-input"' in html


def test_citar_y_ver_los_enlaces(cliente_admin, riego):
    p = riego['p']
    respuesta = cliente_admin.post(
        f'/proyectos/{p.pk}/bitacora/nueva/',
        datos(
            componentes=[riego['esp'].pk],
            objetivos=[riego['objetivo'].pk],
            tareas=[riego['tarea'].pk],
        ),
    )
    e = EntradaBitacora.objects.get()
    assert respuesta.url == e.get_absolute_url()
    html = cliente_admin.get(e.get_absolute_url()).content.decode()
    assert f'href="{riego["esp"].get_absolute_url()}">ESP32-C3</a>' in html
    assert f'/proyectos/{p.pk}/objetivos/#objetivo-{riego["objetivo"].pk}">Regar solo</a>' in html
    assert f'/proyectos/{p.pk}/objetivos/#tarea-{riego["tarea"].pk}">Soldar el relé</a>' in html


def test_no_acepta_lo_de_otro_proyecto(cliente_admin, riego):
    html = cliente_admin.post(
        f'/proyectos/{riego["p"].pk}/bitacora/nueva/',
        datos(componentes=[riego['ajeno'].pk], tareas=[riego['tarea_ajena'].pk]),
    ).content.decode()
    assert 'no es una de las opciones' in html
    assert not EntradaBitacora.objects.exists()


def test_lo_citado_muestra_sus_entradas(cliente_admin, riego):
    e = EntradaBitacora.objects.create(proyecto=riego['p'], titulo='Primer riego', texto='x')
    e.componentes.add(riego['esp'])
    e.objetivos.add(riego['objetivo'])
    e.tareas.add(riego['tarea'])
    ficha = cliente_admin.get(riego['esp'].get_absolute_url()).content.decode()
    assert '<h3 class="h5 mt-3">En la bitácora</h3>' in ficha
    assert f'href="{e.get_absolute_url()}">Primer riego</a>' in ficha
    objetivos = cliente_admin.get(f'/proyectos/{riego["p"].pk}/objetivos/').content.decode()
    assert objetivos.count(f'En la bitácora: <a href="{e.get_absolute_url()}">') == 2
    assert f'id="tarea-{riego["tarea"].pk}"' in objetivos


def test_sigue_citado_aunque_deje_de_ser_material(cliente_admin, riego):
    e = EntradaBitacora.objects.create(proyecto=riego['p'], texto='x')
    e.componentes.add(riego['esp'])
    Material.objects.filter(componente=riego['esp']).delete()
    html = cliente_admin.get(f'/proyectos/{riego["p"].pk}/bitacora/{e.pk}/editar/').content.decode()
    assert 'ESP32-C3' in html and 'checked' in html


def test_sin_nada_que_citar_no_aparece(cliente_admin):
    p = Proyecto.objects.create(nombre='Vacío')
    html = cliente_admin.get(f'/proyectos/{p.pk}/bitacora/nueva/').content.decode()
    assert 'Lo que cita' not in html


def test_consultas_acotadas(cliente_admin, riego, django_assert_max_num_queries):
    for i in range(5):
        e = EntradaBitacora.objects.create(proyecto=riego['p'], texto=f'e{i}')
        e.tareas.add(riego['tarea'])
        e.componentes.add(riego['esp'])
    with django_assert_max_num_queries(8):
        cliente_admin.get(f'/proyectos/{riego["p"].pk}/objetivos/')
    # Iteración 9: más las fotos de la bitácora (DOC-7) y los equivalentes (CAT-8).
    with django_assert_max_num_queries(16):
        cliente_admin.get(riego['esp'].get_absolute_url())
