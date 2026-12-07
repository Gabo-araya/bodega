"""Iteración 8, paso 3: etiquetas en los componentes (CAT-4, D-038)."""

import pytest

from core import busqueda
from core.models import Etiqueta
from inventario.models import Categoria, Componente
from proyectos.models import Proyecto

# Iteración 12 (D-068): el buscador también busca en la ayuda; aquí se cuentan solo los de la base.
pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures('sin_ayuda')]


@pytest.fixture
def categoria():
    return Categoria.objects.first()


def datos_formulario(categoria, **extra):
    """Lo mínimo del formulario del componente, con sus filas vacías."""
    datos = {'nombre': 'ESP32-C3', 'categoria': categoria.pk, 'activo': 'on'}
    for prefijo in ('especificaciones', 'existencias', 'enlaces'):
        datos |= {f'{prefijo}-TOTAL_FORMS': 0, f'{prefijo}-INITIAL_FORMS': 0}
    return datos | extra


def test_crear_con_etiquetas_reusa_las_de_proyectos(cliente_admin, categoria):
    Etiqueta.objects.create(nombre='WiFi')  # De un proyecto
    respuesta = cliente_admin.post(
        '/inventario/nuevo/',
        datos_formulario(categoria, etiquetas_texto='wifi, bajo  consumo, WIFI'),
    )
    assert respuesta.status_code == 302, respuesta.content.decode()[:3000]
    c = Componente.objects.get(nombre='ESP32-C3')
    assert sorted(e.nombre for e in c.etiquetas.all()) == ['WiFi', 'bajo consumo']
    assert Etiqueta.objects.count() == 2


def test_editar_muestra_y_quita(cliente_admin, categoria):
    c = Componente.objects.create(nombre='ESP32-C3', categoria=categoria)
    c.etiquetas.add(Etiqueta.objects.create(nombre='wifi'))
    html = cliente_admin.get(f'/inventario/{c.pk}/editar/').content.decode()
    assert 'value="wifi"' in html
    cliente_admin.post(f'/inventario/{c.pk}/editar/', datos_formulario(categoria))
    assert not c.etiquetas.exists()


def test_demasiadas(cliente_admin, categoria):
    texto = ', '.join(f'e{i}' for i in range(11))
    html = cliente_admin.post(
        '/inventario/nuevo/', datos_formulario(categoria, etiquetas_texto=texto)
    ).content.decode()
    assert 'Como máximo 10 etiquetas.' in html and not Componente.objects.exists()


def test_ficha_lista_y_filtro(cliente_admin, categoria):
    wifi = Etiqueta.objects.create(nombre='wifi')
    Etiqueta.objects.create(nombre='solo-de-proyecto').proyectos.add(
        Proyecto.objects.create(nombre='P')
    )
    con = Componente.objects.create(nombre='ESP32-C3', categoria=categoria)
    con.etiquetas.add(wifi)
    Componente.objects.create(nombre='Resistor XQ', categoria=categoria)
    assert '>wifi</span>' in cliente_admin.get(con.get_absolute_url()).content.decode()
    html = cliente_admin.get('/inventario/', {'etiqueta': wifi.pk}).content.decode()
    assert 'ESP32-C3' in html and 'Resistor XQ' not in html and '>wifi</span>' in html
    # El filtro solo ofrece las etiquetas que tienen componentes.
    assert f'<option value="{wifi.pk}"' in html and 'solo-de-proyecto' not in html


def test_csv_y_busqueda_global(cliente_admin, categoria):
    c = Componente.objects.create(nombre='ESP32-C3', categoria=categoria)
    c.etiquetas.add(Etiqueta.objects.create(nombre='bajo consumo'))
    p = Proyecto.objects.create(nombre='Riego')
    p.etiquetas.add(Etiqueta.objects.get(nombre='bajo consumo'))
    csv = cliente_admin.get('/inventario/csv/').content.decode('utf-8-sig')
    assert ';bajo consumo;' in csv
    grupos = {g.titulo: [r.titulo for r in g.resultados] for g in busqueda.buscar('bajo consumo')}
    # Desde la iteración 14, también la etiqueta misma.
    assert grupos == {
        'Componentes': ['ESP32-C3'],
        'Etiquetas': ['bajo consumo'],
        'Proyectos': ['Riego'],
    }


def test_una_etiqueta_no_repite_resultados(categoria):
    c = Componente.objects.create(nombre='Sensor wifi', categoria=categoria)
    c.etiquetas.add(
        Etiqueta.objects.create(nombre='wifi'), Etiqueta.objects.create(nombre='wifi 6')
    )
    grupos = {g.titulo: [r.titulo for r in g.resultados] for g in busqueda.buscar('wifi')}
    assert grupos['Componentes'] == ['Sensor wifi']
    assert grupos['Etiquetas'] == ['wifi', 'wifi 6']  # Iteración 14: también las etiquetas
