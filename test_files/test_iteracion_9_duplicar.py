"""Iteración 9, paso 4: duplicar un proyecto y proyectos relacionados (PRY-10, PRY-9, D-045)."""

import pytest
from django.db import IntegrityError, transaction

from core.models import Etiqueta
from inventario.models import Categoria, Componente, Existencia, Ubicacion
from proyectos.models import (
    EntradaBitacora,
    Material,
    Objetivo,
    Proyecto,
    Relacion,
    Situacion,
    Tarea,
)
from proyectos.servicios import duplicar, relacionados

pytestmark = pytest.mark.django_db


@pytest.fixture
def riego():
    p = Proyecto.objects.create(
        nombre='Riego',
        resumen='Riega solo',
        descripcion='## Idea',
        repositorio='https://ejemplo.cl/riego',
        estado='funcionando',
    )
    p.etiquetas.add(Etiqueta.objects.create(nombre='wifi'))
    medir = Objetivo.objects.create(
        proyecto=p, texto='Medir', estado='cumplido', nota_resultado='Sí'
    )
    Objetivo.objects.create(proyecto=p, texto='Solar', estado='descartado')
    Tarea.objects.create(proyecto=p, objetivo=medir, titulo='Calibrar', estado='en_curso')
    Tarea.objects.create(proyecto=p, titulo='Soldar', estado='hecha')
    Tarea.objects.create(proyecto=p, titulo='Dibujar', estado='descartada')
    esp = Componente.objects.create(nombre='ESP32', categoria=Categoria.objects.first())
    Existencia.objects.create(
        componente=esp, ubicacion=Ubicacion.objects.create(nombre='C'), cantidad=5
    )
    Material.objects.create(
        proyecto=p, componente=esp, cantidad=1, rol='Cerebro', situacion=Situacion.INSTALADO
    )
    Material.objects.create(proyecto=p, componente=esp, cantidad=2, situacion=Situacion.ASIGNADO)
    EntradaBitacora.objects.create(proyecto=p, texto='Funcionó')
    return p


def test_duplicar_copia_lo_acordado(riego):
    copia = duplicar(riego, 'Riego v2')
    assert (copia.resumen, copia.descripcion, copia.repositorio) == (
        'Riega solo',
        '## Idea',
        'https://ejemplo.cl/riego',
    )
    assert copia.estado == 'idea' and copia.cambios_de_estado.count() == 1
    assert [e.nombre for e in copia.etiquetas.all()] == ['wifi']
    # Objetivos no descartados, como pendientes y sin «cómo resultó».
    assert [(o.texto, o.estado, o.nota_resultado) for o in copia.objetivos.all()] == [
        ('Medir', 'pendiente', '')
    ]
    # Tareas sin terminar, como pendientes, con su objetivo de la copia.
    (tarea,) = copia.tareas.all()
    assert (tarea.titulo, tarea.estado, tarea.objetivo.proyecto) == ('Calibrar', 'pendiente', copia)
    # Todos los materiales, como considerados: nada se reserva.
    assert sorted((m.cantidad, m.situacion, m.rol) for m in copia.materiales.all()) == [
        (1, 'considerado', 'Cerebro'),
        (2, 'considerado', ''),
    ]
    assert not copia.bitacora.exists() and not copia.adjuntos.exists()
    # Queda relacionado con el original, y se ve desde ambos.
    assert [p.otro for p in relacionados.de(riego, Proyecto.objects.all())] == [copia]
    assert [p.otro for p in relacionados.de(copia, Proyecto.objects.all())] == [riego]


def test_duplicar_no_toca_el_inventario(riego):
    antes = Componente.objects.con_cantidades().get().disponible
    duplicar(riego, 'Riego v2')
    assert Componente.objects.con_cantidades().get().disponible == antes


def test_duplicar_desde_la_pagina(cliente_admin, riego):
    url = f'/proyectos/{riego.pk}/duplicar/'
    html = cliente_admin.get(url).content.decode()
    assert 'value="Riego (copia)"' in html
    r = cliente_admin.post(url, {'nombre': '  Riego   v2 '})
    copia = Proyecto.objects.get(nombre='Riego v2')
    assert r.url == copia.get_absolute_url()
    html = cliente_admin.get(r.url).content.decode()
    assert 'Se creó «Riego v2» a partir de «Riego».' in html
    assert f'href="{riego.get_absolute_url()}">Riego</a>' in html  # En «Relacionados»


def test_duplicar_con_nombre_repetido(cliente_admin, riego):
    html = cliente_admin.post(f'/proyectos/{riego.pk}/duplicar/', {'nombre': 'RIEGO'})
    assert 'Ya hay un proyecto con ese nombre' in html.content.decode()
    assert Proyecto.objects.count() == 1


def test_duplicar_es_todo_o_nada(riego, monkeypatch):
    def falla(*args, **kwargs):
        raise RuntimeError('a mitad de camino')

    monkeypatch.setattr(Material.objects, 'bulk_create', falla)
    with pytest.raises(RuntimeError):
        duplicar(riego, 'Riego v2')
    assert Proyecto.objects.count() == 1 and Objetivo.objects.count() == 2


def test_el_boton_esta_en_todas_las_pestanas(cliente_admin, riego):
    for pestana in ('', 'materiales/', 'galeria/'):
        html = cliente_admin.get(f'/proyectos/{riego.pk}/{pestana}').content.decode()
        assert f'href="/proyectos/{riego.pk}/duplicar/"' in html


def test_relacionar_y_quitar(cliente_admin, riego):
    otro = Proyecto.objects.create(nombre='Estación')
    url = f'/proyectos/{otro.pk}/relacionados/'
    r = cliente_admin.post(url, {'otro': riego.pk, 'nota': 'Usa su sensor'})
    assert r.url == url
    html = cliente_admin.get(riego.get_absolute_url()).content.decode()
    assert f'href="{otro.get_absolute_url()}">Estación</a>' in html and 'Usa su sensor' in html
    # No se ofrece de nuevo, ni el mismo proyecto.
    html = cliente_admin.get(url).content.decode()
    opciones = html.split('name="otro"')[1].split('</select>')[0]
    assert '>Riego<' not in opciones and '>Estación<' not in opciones
    par = Relacion.objects.get()
    assert cliente_admin.post(f'{url}{par.pk}/quitar/').url == url
    assert not Relacion.objects.exists()


def test_la_base_no_acepta_pares_repetidos(riego):
    otro = Proyecto.objects.create(nombre='Otro')
    relacionados.marcar(otro, riego)
    a, b = sorted((riego.pk, otro.pk))
    for x, y in ((a, b), (b, a), (a, a)):
        with pytest.raises(IntegrityError), transaction.atomic():
            Relacion.objects.create(proyecto_a_id=x, proyecto_b_id=y)


def test_quitar_solo_un_par_propio(cliente_admin, riego):
    a, b, c = (Proyecto.objects.create(nombre=n) for n in 'ABC')
    par = relacionados.marcar(a, b)
    assert cliente_admin.post(f'/proyectos/{c.pk}/relacionados/{par.pk}/quitar/').status_code == 404
    assert cliente_admin.get(f'/proyectos/{a.pk}/relacionados/{par.pk}/quitar/').status_code == 405


def test_se_borra_con_el_proyecto(riego):
    otro = Proyecto.objects.create(nombre='Otro')
    relacionados.marcar(riego, otro)
    otro.delete()
    assert not Relacion.objects.exists()


def test_exige_sesion(cliente_admin, riego):
    cliente_admin.logout()
    for url in (f'/proyectos/{riego.pk}/duplicar/', f'/proyectos/{riego.pk}/relacionados/'):
        assert cliente_admin.get(url).status_code == 302
