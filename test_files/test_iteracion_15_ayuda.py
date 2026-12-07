"""Iteración 15, paso 2 (D-078): «Mis notas» en cada tema de la ayuda y temas propios."""

import pytest

from core import ayuda
from core.ayuda_edicion import slug_libre
from core.models import NotaAyuda, TemaPropio

pytestmark = pytest.mark.django_db


def test_agregar_editar_y_quitar_mis_notas(cliente_admin):
    html = cliente_admin.get('/ayuda/inventario/').content.decode()
    assert 'Agregar mis notas' in html and 'href="/ayuda/inventario/notas/"' in html
    pagina = cliente_admin.get('/ayuda/inventario/notas/').content.decode()
    assert 'data-markdown=""' in pagina and 'Mis notas en «Inventario y componentes»' in pagina
    r = cliente_admin.post(
        '/ayuda/inventario/notas/', {'texto': 'Las **resistencias** van en la caja roja.'}
    )
    assert r.status_code == 302 and r.url == '/ayuda/inventario/#mis-notas'
    html = cliente_admin.get('/ayuda/inventario/').content.decode()
    assert '<strong>resistencias</strong>' in html and 'Editar mis notas' in html
    cliente_admin.post('/ayuda/inventario/notas/', {'texto': '  '})  # Vacío: se quitan
    assert not NotaAyuda.objects.exists()


def test_las_notas_no_cambian_el_tema_de_archivo(cliente_admin):
    antes = ayuda.tema('inventario').texto
    cliente_admin.post('/ayuda/inventario/notas/', {'texto': 'mías'})
    assert ayuda.tema('inventario').texto == antes and ayuda.notas('inventario') == 'mías'


def test_notas_solo_en_temas_de_archivo(cliente_admin):
    TemaPropio.objects.create(titulo='Mío', slug='mio')
    assert cliente_admin.get('/ayuda/mio/notas/').status_code == 404
    assert cliente_admin.get('/ayuda/no-existe/notas/').status_code == 404


def test_crear_editar_y_quitar_un_tema_propio(cliente_admin):
    html = cliente_admin.get('/ayuda/').content.decode()
    assert 'href="/ayuda/nuevo/"' in html and 'Mis temas' in html
    r = cliente_admin.post(
        '/ayuda/nuevo/', {'titulo': 'Cómo ordeno el taller', 'texto': 'Primero **las cajas**.'}
    )
    assert r.status_code == 302 and r.url == '/ayuda/como-ordeno-el-taller/'
    html = cliente_admin.get(r.url).content.decode()
    assert '<strong>las cajas</strong>' in html and 'Tema propio' in html
    assert 'aria-label="Editar Cómo ordeno el taller"' in html
    # Renombrar no cambia la dirección.
    cliente_admin.post(
        '/ayuda/como-ordeno-el-taller/editar/', {'titulo': 'El taller', 'texto': 'x'}
    )
    assert TemaPropio.objects.get().slug == 'como-ordeno-el-taller'
    assert '>El taller</a>' in cliente_admin.get('/ayuda/').content.decode()
    r = cliente_admin.post('/ayuda/como-ordeno-el-taller/quitar/')
    assert r.status_code == 302 and not TemaPropio.objects.exists()


def test_el_slug_no_repite_temas_de_archivo_ni_propios():
    assert slug_libre('Inventario') == 'inventario-2'  # «inventario» es un tema de archivo
    assert slug_libre('Nuevo') == 'nuevo-2'  # /ayuda/nuevo/ es crear
    TemaPropio.objects.create(titulo='Trucos', slug='trucos')
    assert slug_libre('Trucos') == 'trucos-2'
    assert slug_libre('¡¡!!') == 'tema'


def test_la_busqueda_encuentra_notas_y_temas_propios():
    NotaAyuda.objects.create(tema='inventario', texto='La caja zorzal tiene los relés.')
    TemaPropio.objects.create(titulo='Soldadura zorzal', slug='soldadura', texto='Estaño 60/40.')
    encontrados = [(t.slug, t.propio) for t, _ in ayuda.buscar('zorzal')]
    assert encontrados == [('soldadura', True), ('inventario', False)]


def test_el_agente_ve_temas_propios_y_notas(client, admin):
    from agentes.models import Permiso, TokenAgente

    secreto = TokenAgente.crear('Claude', Permiso.LECTURA, admin)[1]
    NotaAyuda.objects.create(tema='inventario', texto='mis notas')
    TemaPropio.objects.create(titulo='Mío', slug='mio', texto='hola')
    cabecera = {'HTTP_AUTHORIZATION': f'Bearer {secreto}'}
    temas = client.get('/api/v1/ayuda/', **cabecera).json()['temas']
    assert temas[-1] == {'tema': 'mio', 'titulo': 'Mío', 'resumen': 'hola', 'propio': True}
    tema = client.get('/api/v1/ayuda/inventario/', **cabecera).json()
    assert tema['notas'] == 'mis notas' and tema['propio'] is False
