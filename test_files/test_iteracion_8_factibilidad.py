"""Iteración 8, paso 2: lista de proyectos filtrable por factibilidad (FAC-2)."""

import pytest

from inventario.models import Categoria, Componente, Existencia, Ubicacion
from proyectos.models import EstadoProyecto, Material, Proyecto, Situacion
from proyectos.servicios import cuanto_falta

pytestmark = pytest.mark.django_db


@pytest.fixture
def proyectos():
    categoria = Categoria.objects.first()
    caja = Ubicacion.objects.create(nombre='Caja')
    hay = Componente.objects.create(nombre='Hay', categoria=categoria)
    Existencia.objects.create(componente=hay, ubicacion=caja, cantidad=2)
    no_hay = [
        Componente.objects.create(nombre=f'No hay {i}', categoria=categoria) for i in range(3)
    ]

    def proyecto(nombre, *componentes, estado=EstadoProyecto.IDEA):
        p = Proyecto.objects.create(nombre=nombre, estado=estado)
        for c in componentes:
            Material.objects.create(proyecto=p, componente=c, cantidad=1)
        return p

    return {
        'ahora': proyecto('Ahora', hay),
        'uno': proyecto('Falta uno', hay, no_hay[0]),
        'dos': proyecto('Faltan dos', *no_hay[:2], estado=EstadoProyecto.EN_CURSO),
        'tres': proyecto('Faltan tres', *no_hay),
        'vacio': proyecto('Sin materiales'),
    }


def test_cuanto_falta(proyectos, django_assert_num_queries):
    # Materiales, equivalentes (desde la iteración 9) y cantidades, para todos.
    with django_assert_num_queries(3):
        faltan = cuanto_falta(Proyecto.objects.values('pk'))
    p = proyectos
    assert faltan == {p['ahora'].pk: 0, p['uno'].pk: 1, p['dos'].pk: 2, p['tres'].pk: 3}


def test_instalado_no_cuenta(proyectos):
    Material.objects.filter(proyecto=proyectos['uno']).update(situacion=Situacion.INSTALADO)
    assert proyectos['uno'].pk not in cuanto_falta([proyectos['uno'].pk])


@pytest.mark.parametrize(
    'armar, esperado',
    [
        ('ahora', ['Ahora']),
        ('poco', ['Faltan dos', 'Falta uno']),
        ('mucho', ['Faltan tres']),
        ('no-existe', ['Sin materiales', 'Faltan tres', 'Faltan dos', 'Falta uno', 'Ahora']),
    ],
)
def test_filtro(cliente_admin, proyectos, armar, esperado):
    html = cliente_admin.get('/proyectos/', {'armar': armar}).content.decode()
    nombres = [n for n in esperado if f'>{n}</a>' in html]
    assert nombres == esperado
    todos = {'Ahora', 'Falta uno', 'Faltan dos', 'Faltan tres', 'Sin materiales'}
    assert not any(f'>{n}</a>' in html for n in todos - set(esperado))


def test_se_combina_con_el_estado(cliente_admin, proyectos):
    html = cliente_admin.get('/proyectos/', {'armar': 'poco', 'estado': 'idea'}).content.decode()
    assert '>Falta uno</a>' in html and '>Faltan dos</a>' not in html


def test_cada_fila_dice_cuanto_falta(cliente_admin, proyectos):
    html = cliente_admin.get('/proyectos/').content.decode()
    assert 'Se puede armar</div>' in html
    assert 'Falta 1 componente</div>' in html and 'Faltan 3 componentes</div>' in html


def test_consultas_acotadas(cliente_admin, proyectos, django_assert_max_num_queries):
    # Iteración 9: más los equivalentes, en el filtro y en las filas (FAC-4).
    with django_assert_max_num_queries(14):
        cliente_admin.get('/proyectos/', {'armar': 'poco'})
