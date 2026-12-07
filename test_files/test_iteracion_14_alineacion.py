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
