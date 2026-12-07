"""Iteración 14, paso 1: el paginador también arriba, y paginador y botones de guardar a la
derecha (pedido del usuario)."""

import pytest

from inventario.models import Categoria, Componente, Ubicacion

pytestmark = pytest.mark.django_db


def test_el_paginador_va_arriba_y_abajo_a_la_derecha(cliente_admin):
    categoria = Categoria.objects.first()
    Componente.objects.bulk_create(
        Componente(nombre=f'C{i:02}', categoria=categoria) for i in range(30)
    )
    Ubicacion.objects.bulk_create(Ubicacion(nombre=f'U{i:02}') for i in range(30))
    for url in ('/inventario/', '/inventario/ubicaciones/'):
        html = cliente_admin.get(url).content.decode()
        arriba = html.index('aria-label="Páginas de resultados, arriba"')
        abajo = html.index('aria-label="Páginas de resultados"')
        assert arriba < html.index('<table') < abajo, url
        assert html.count('<ul class="pagination flex-wrap justify-content-end') == 2, url
        # Los dos con sus números (el rango no se gasta en el de arriba).
        assert html.count('<span class="visually-hidden">Página </span>2</a>') == 2, url


def test_sin_otras_paginas_no_hay_paginador(cliente_admin):
    assert 'Páginas de resultados' not in cliente_admin.get('/inventario/').content.decode()


def test_los_botones_de_guardar_van_a_la_derecha(cliente_admin):
    html = cliente_admin.get('/inventario/nuevo/').content.decode()
    assert html.count('<div class="d-flex flex-wrap justify-content-end gap-2 mb-') == 2


# Iteración 14, paso 2: la búsqueda global llega a todo, agrupada por tipo.


def test_la_busqueda_llega_a_lo_que_faltaba():
    categoria = Categoria.objects.first()
    from compras.models import Tienda
    from core import busqueda
    from core.models import Etiqueta
    from inventario.models import Enlace, Existencia
    from proyectos.models import Objetivo, Proyecto, Tarea

    caja = Ubicacion.objects.create(nombre='Caja zorzal', descripcion='la verde')
    c = Componente.objects.create(nombre='Sensor', categoria=categoria)
    Enlace.objects.create(componente=c, titulo='Hoja zorzal', url='https://ejemplo.cl')
    otro = Componente.objects.create(nombre='Motor', categoria=categoria)
    Existencia.objects.create(componente=otro, ubicacion=caja, cantidad=1, nota='bolsa zorzal')
    Etiqueta.objects.create(nombre='zorzal').componentes.add(c)
    p = Proyecto.objects.create(nombre='Riego')
    Objetivo.objects.create(proyecto=p, texto='Medir el zorzal')
    Tarea.objects.create(proyecto=p, titulo='Soldar el zorzal')
    Tienda.objects.create(nombre='Zorzal Electrónica')
    grupos = {g.titulo: g.resultados for g in busqueda.buscar('zorzal')}
    assert [r.titulo for r in grupos['Componentes']] == ['Motor', 'Sensor']
    assert [(r.titulo, r.url) for r in grupos['Ubicaciones']] == [
        ('Caja zorzal', f'/inventario/?ubicacion={caja.pk}')
    ]
    assert grupos['Etiquetas'][0].detalle == '1 componente · 0 proyectos'
    assert [r.titulo for r in grupos['Objetivos y tareas']] == [
        'Medir el zorzal',
        'Soldar el zorzal',
    ]
    assert grupos['Objetivos y tareas'][1].url == f'/proyectos/{p.pk}/objetivos/'
    assert grupos['Tiendas'][0].detalle == '0 pedidos'


def test_la_pagina_tiene_un_indice_por_tipo(cliente_admin):
    categoria = Categoria.objects.first()
    Componente.objects.create(nombre='Relé grande', categoria=categoria)
    html = cliente_admin.get('/buscar/', {'q': 'rele'}).content.decode()
    assert '<nav aria-label="Tipos de resultado"' in html
    assert 'href="#grupo-1"' in html and 'Componentes <span class="badge' in html
