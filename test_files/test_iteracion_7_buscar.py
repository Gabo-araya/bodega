"""Iteración 7, paso 3: búsqueda global (BUS-1, BUS-3, D-033)."""

import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from archivos.servicios import crear_adjunto
from compras.models import LineaPedido, Pedido, Tienda
from core import busqueda
from inventario.models import Categoria, Componente, Especificacion
from proyectos.models import EntradaBitacora, Proyecto

# Iteración 12 (D-068): el buscador también busca en la ayuda; aquí se cuentan solo los de la base.
pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures('sin_ayuda')]


def foto():
    datos = io.BytesIO()
    Image.new('RGB', (20, 10), 'red').save(datos, format='PNG')
    return SimpleUploadedFile('f.png', datos.getvalue())


@pytest.fixture
def datos():
    rele = Componente.objects.create(
        nombre='Módulo relé', modelo='SRD-05VDC', categoria=Categoria.objects.first()
    )
    esp = Componente.objects.create(nombre='ESP32-C3', categoria=Categoria.objects.first())
    Especificacion.objects.create(
        componente=esp, nombre='Voltaje de operación', valor='3,3', unidad='V'
    )
    crear_adjunto(foto(), componente=esp, titulo='Pinout del ESP32', texto_alternativo='Pines')
    riego = Proyecto.objects.create(nombre='Riego', descripcion='Un relé abre la válvula')
    EntradaBitacora.objects.create(
        proyecto=riego, titulo='El relé no conmuta', texto='x', tipo='error'
    )
    pedido = Pedido.objects.create(tienda=Tienda.objects.create(nombre='Tienda XQ'))
    LineaPedido.objects.create(pedido=pedido, componente=rele, cantidad=2, precio_unitario=1)
    return {'rele': rele, 'esp': esp, 'riego': riego, 'pedido': pedido}
    # fmt: skip


def titulos(texto):
    return {g.titulo: [r.titulo for r in g.resultados] for g in busqueda.buscar(texto)}


def test_rele_en_todo(datos):
    r = titulos('rele')
    assert r['Componentes'] == ['Módulo relé']
    assert r['Proyectos'] == ['Riego']
    assert r['Bitácora'] == ['El relé no conmuta']
    assert len(r['Pedidos']) == 1  # Por el componente de su línea
    assert 'Especificaciones' not in r and 'Archivos' not in r
    assert r['Categorías'] == ['Actuadores y motores › Relés']  # Iteración 14


@pytest.mark.parametrize('texto', ['3,3 V', '3,3v', 'voltaje de operacion', '3,3'])
def test_especificaciones(datos, texto):
    assert titulos(texto)['Especificaciones'] == ['ESP32-C3']


def test_archivos_llevan_a_su_dueno(datos):
    (grupo,) = busqueda.buscar('pinout')
    assert grupo.titulo == 'Archivos'
    assert grupo.resultados[0].url == datos['esp'].get_absolute_url() + '#adjuntos'
    assert 'ESP32-C3' in grupo.resultados[0].detalle


def test_muy_corto_o_vacio():
    assert busqueda.buscar('') == [] and busqueda.buscar(' a ') == []


def test_limite_por_grupo():
    categoria = Categoria.objects.first()
    for i in range(busqueda.LIMITE + 2):
        Componente.objects.create(nombre=f'Resistor {i:02}', categoria=categoria)
    (grupo,) = busqueda.buscar('resistor')
    assert len(grupo.resultados) == busqueda.LIMITE and grupo.hay_mas


def test_pagina(cliente_admin, datos):
    html = cliente_admin.get('/buscar/', {'q': 'relé'}).content.decode()
    # Desde la iteración 11, la búsqueda es un cuadro en la cabecera (D-052), con lo buscado.
    assert 'id="buscar-cabecera" name="q"' in html and 'action="/buscar/"' in html
    assert 'value="relé"' in html and 'autofocus' not in html
    assert f'href="{datos["rele"].get_absolute_url()}"' in html
    assert '5 resultados' in html  # Desde la iteración 14, también la categoría «Relés»
    assert '<h2 id="grupo-1" class="h5 border-bottom pb-1" tabindex="-1">' in html


def test_pagina_sin_resultados_y_corta(cliente_admin):
    assert 'No se encontró «zzz»' in cliente_admin.get('/buscar/?q=zzz').content.decode()
    assert 'al menos dos letras' in cliente_admin.get('/buscar/?q=a').content.decode()
    assert 'autofocus' in cliente_admin.get('/buscar/').content.decode()


def test_texto_hostil_se_escapa(cliente_admin):
    html = cliente_admin.get('/buscar/', {'q': '<script>x</script>'}).content.decode()
    assert '<script>x' not in html


def test_consultas_acotadas(cliente_admin, datos, django_assert_max_num_queries):
    # Sesión, usuario, los avisos del menú y una por grupo (objetivos y tareas, dos): desde la
    # iteración 14 hay 12. Más el árbol de categorías, que se lee solo porque coincide «Relés».
    # Desde la 15, dos más para la ayuda: los temas propios y las notas (D-078).
    with django_assert_max_num_queries(18):
        cliente_admin.get('/buscar/', {'q': 'rele'})


def test_exige_sesion(client):
    assert client.get('/buscar/?q=rele').status_code == 302
