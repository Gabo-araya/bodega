"""Iteración 9, paso 3: factibilidad con equivalentes (FAC-4, D-044)."""

import pytest

from inventario import equivalentes
from inventario.models import Categoria, Componente, Existencia, Ubicacion
from proyectos.models import Material, Proyecto, Situacion
from proyectos.servicios import armables, cuanto_falta, factibilidad

pytestmark = pytest.mark.django_db


@pytest.fixture
def taller():
    categoria = Categoria.objects.first()
    caja = Ubicacion.objects.create(nombre='Caja')

    def componente(nombre, hay=0):
        c = Componente.objects.create(nombre=nombre, categoria=categoria)
        if hay:
            Existencia.objects.create(componente=c, ubicacion=caja, cantidad=hay)
        return c

    original = componente('ESP32 original')  # No hay
    clon = componente('ESP32 clon', hay=3)
    lejano = componente('Clon del clon', hay=10)  # Equivale al clon, no al original
    equivalentes.marcar(original, clon, 'Mismo pinout')
    equivalentes.marcar(clon, lejano)
    return {'original': original, 'clon': clon, 'lejano': lejano}


def proyecto(nombre, *materiales):
    p = Proyecto.objects.create(nombre=nombre)
    for componente, cantidad in materiales:
        Material.objects.create(proyecto=p, componente=componente, cantidad=cantidad)
    return p


def test_un_equivalente_disponible_cuenta(taller):
    p = proyecto('Riego', (taller['original'], 2))
    assert cuanto_falta([p.pk]) == {p.pk: 0}
    assert armables([p]) == [p]
    (f,) = factibilidad(p.materiales.all())
    assert (f.sin_equivalentes, f.falta) == (2, 0)
    assert f.cubierto == [(taller['clon'], 2)]


def test_si_no_alcanza_falta_el_resto(taller):
    p = proyecto('Riego', (taller['original'], 5))
    assert cuanto_falta([p.pk]) == {p.pk: 1}
    (f,) = factibilidad(p.materiales.all())
    assert f.falta == 2 and f.cubierto == [(taller['clon'], 3)]


def test_sin_cadenas(taller):
    # El clon del clon no equivale al original, aunque haya 10.
    p = proyecto('Riego', (taller['original'], 4))
    assert cuanto_falta([p.pk]) == {p.pk: 1}


def test_no_se_cuenta_dos_veces_en_el_mismo_proyecto(taller):
    # El proyecto usa 2 clones él mismo: al original solo le queda 1 de sobra.
    p = proyecto('Riego', (taller['original'], 2), (taller['clon'], 2))
    assert cuanto_falta([p.pk]) == {p.pk: 1}
    f = {f.componente: f for f in factibilidad(p.materiales.all())}[taller['original']]
    assert f.falta == 1 and f.cubierto == [(taller['clon'], 1)]


def test_lo_reservado_en_otro_proyecto_no_esta_disponible(taller):
    otro = proyecto('Otro', (taller['clon'], 3))
    otro.materiales.update(situacion=Situacion.ASIGNADO)
    p = proyecto('Riego', (taller['original'], 1))
    assert cuanto_falta([p.pk])[p.pk] == 1


def test_la_pestana_materiales_lo_avisa(cliente_admin, taller):
    p = proyecto('Riego', (taller['original'], 2))
    html = cliente_admin.get(f'/proyectos/{p.pk}/materiales/').content.decode()
    assert (
        'Se puede armar: todo lo que falta instalar está disponible o reservado, contando' in html
    )
    assert 'Con equivalentes:' in html
    enlace = f'href="{taller["clon"].get_absolute_url()}">ESP32 clon</a>.'
    assert 'faltan 2, pero hay' in html and f'2 de <a class="alert-link" {enlace}' in html
    assert f'/proyectos/{p.pk}/materiales/editar/' in html


def test_la_pestana_dice_lo_que_falta_aun_con_equivalentes(cliente_admin, taller):
    p = proyecto('Riego', (taller['original'], 5))
    html = cliente_admin.get(f'/proyectos/{p.pk}/materiales/').content.decode()
    assert 'Con lo disponible no alcanza' in html
    assert 'los equivalentes cubren parte' in html
    assert 'Con equivalentes:' in html


def test_sin_equivalentes_la_pestana_sigue_igual(cliente_admin, taller):
    sin = Componente.objects.create(nombre='Sin par', categoria=Categoria.objects.first())
    p = proyecto('Riego', (sin, 1))
    html = cliente_admin.get(f'/proyectos/{p.pk}/materiales/').content.decode()
    assert 'Con lo disponible no alcanza' in html and 'Con equivalentes' not in html


def test_lista_filtrada_por_se_puede_armar(cliente_admin, taller):
    p = proyecto('Riego', (taller['original'], 2))
    html = cliente_admin.get('/proyectos/', {'armar': 'ahora'}).content.decode()
    assert p.nombre in html
