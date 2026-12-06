"""Iteración 4, paso 2: lista, ficha en pestañas y formulario de proyectos."""

import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from archivos.servicios import crear_adjunto
from core.formularios import separar_etiquetas
from core.models import Etiqueta
from proyectos.models import CambioEstado, EstadoProyecto, Proyecto

pytestmark = pytest.mark.django_db


def foto(nombre='f.png'):
    datos = io.BytesIO()
    Image.new('RGB', (20, 10), 'red').save(datos, format='PNG')
    return SimpleUploadedFile(nombre, datos.getvalue())


@pytest.fixture
def riego():
    p = Proyecto.objects.create(
        nombre='Riego automático',
        resumen='Riega el huerto según la humedad',
        descripcion='## Idea\n\nUn **ESP32** y un sensor. <script>alert(1)</script>',
        repositorio='https://github.com/ejemplo/riego',
    )
    p.etiquetas.add(Etiqueta.objects.create(nombre='wifi'))
    return p


def datos(**cambios):
    return {
        'nombre': 'Estación',
        'estado': 'idea',
        'resumen': '',
        'descripcion': '',
        'repositorio': '',
        'etiquetas_texto': '',
        **cambios,
    }


def test_en_el_menu(cliente_admin):
    html = cliente_admin.get('/proyectos/').content.decode()
    assert 'href="/proyectos/"' in html
    assert 'iteración 4' not in html
    assert 'Todavía no hay proyectos' in html


def test_exige_sesion(client, riego):
    for url in (
        '/proyectos/',
        f'/proyectos/{riego.pk}/',
        f'/proyectos/{riego.pk}/archivos/',
        '/proyectos/nuevo/',
    ):
        assert client.get(url).status_code == 302, url


def test_lista_y_filtros(cliente_admin, riego):
    Proyecto.objects.create(nombre='Estación meteorológica', estado=EstadoProyecto.EN_CURSO)
    html = cliente_admin.get('/proyectos/').content.decode()
    assert 'Riego automático' in html and 'Riega el huerto' in html and 'wifi' in html
    assert '2 proyectos' in html
    html = cliente_admin.get('/proyectos/?estado=en_curso').content.decode()
    assert 'Estación' in html and 'Riego automático' not in html
    etiqueta = Etiqueta.objects.get().pk
    html = cliente_admin.get(f'/proyectos/?etiqueta={etiqueta}').content.decode()
    assert 'Riego automático' in html and 'Estación' not in html
    html = cliente_admin.get('/proyectos/?q=huerto').content.decode()
    assert '1 proyecto' in html


def test_lista_htmx_devuelve_fragmento(cliente_admin, riego):
    html = cliente_admin.get('/proyectos/?q=riego', HTTP_HX_REQUEST='true').content.decode()
    assert '<nav' not in html and 'Riego automático' in html


def test_lista_en_consultas_acotadas(cliente_admin, riego, django_assert_max_num_queries):
    for i in range(5):
        Proyecto.objects.create(nombre=f'P{i}').etiquetas.add(Etiqueta.objects.get())
    with django_assert_max_num_queries(9):
        cliente_admin.get('/proyectos/')


def test_resumen(cliente_admin, riego):
    html = cliente_admin.get(riego.get_absolute_url()).content.decode()
    assert '<strong>ESP32</strong>' in html
    assert '<script>alert' not in html  # Markdown sanitizado (SEG-2)
    assert 'href="https://github.com/ejemplo/riego"' in html
    assert 'se anotó como «Idea»' in html
    # Pestañas como páginas: la actual marcada.
    assert 'aria-current="page">Resumen</a>' in html
    assert f'href="/proyectos/{riego.pk}/archivos/"' in html


def test_archivos_y_portada(cliente_admin, riego):
    url = f'/proyectos/{riego.pk}/archivos/'
    html = cliente_admin.get(url).content.decode()
    assert 'aria-current="page">Archivos</a>' in html
    assert f'/proyectos/{riego.pk}/adjuntos/nuevo/' in html
    # Subir una foto vuelve a la pestaña de archivos.
    r = cliente_admin.post(
        f'/proyectos/{riego.pk}/adjuntos/nuevo/',
        {
            'archivo': foto(),
            'titulo': 'Montado',
            'tipo': 'foto',
            'texto_alternativo': 'Placa en la maceta',
        },
    )
    assert r['Location'] == f'{url}#adjuntos'
    adjunto = riego.adjuntos.get()
    assert 'como portada' in cliente_admin.get(url).content.decode()
    # Elegirla como portada en el formulario.
    editar = cliente_admin.get(f'/proyectos/{riego.pk}/editar/').content.decode()
    assert 'name="portada"' in editar and 'Montado' in editar
    cliente_admin.post(
        f'/proyectos/{riego.pk}/editar/',
        datos(nombre=riego.nombre, portada=adjunto.pk, etiquetas_texto='wifi'),
    )
    riego.refresh_from_db()
    assert riego.portada == adjunto
    html = cliente_admin.get(riego.get_absolute_url()).content.decode()
    assert 'alt="Placa en la maceta"' in html


def test_portada_de_otro_proyecto_no_vale(cliente_admin, riego):
    otro = Proyecto.objects.create(nombre='Otro')
    ajena = crear_adjunto(foto(), proyecto=otro, titulo='Ajena', texto_alternativo='x')
    crear_adjunto(foto(), proyecto=riego, titulo='Propia', texto_alternativo='y')
    r = cliente_admin.post(
        f'/proyectos/{riego.pk}/editar/', datos(nombre=riego.nombre, portada=ajena.pk)
    )
    assert r.status_code == 200
    riego.refresh_from_db()
    assert riego.portada is None


def test_nuevo_sin_portada_y_con_etiquetas(cliente_admin, riego):
    assert 'name="portada"' not in cliente_admin.get('/proyectos/nuevo/').content.decode()
    r = cliente_admin.post('/proyectos/nuevo/', datos(etiquetas_texto='WiFi, bajo  consumo, wifi'))
    p = Proyecto.objects.get(nombre='Estación')
    assert r['Location'] == p.get_absolute_url()
    # La existente se reutiliza aunque cambien las mayúsculas.
    assert sorted(e.nombre for e in p.etiquetas.all()) == ['bajo consumo', 'wifi']
    assert Etiqueta.objects.count() == 2


def test_cambio_de_estado_desde_el_formulario(cliente_admin, riego):
    cliente_admin.post(
        f'/proyectos/{riego.pk}/editar/', datos(nombre=riego.nombre, estado='en_curso')
    )
    assert CambioEstado.objects.filter(proyecto=riego, anterior='idea', nuevo='en_curso').exists()
    html = cliente_admin.get(riego.get_absolute_url()).content.decode()
    assert 'Idea → En curso' in html


def test_errores(cliente_admin, riego):
    html = cliente_admin.post(
        '/proyectos/nuevo/',
        datos(
            nombre='Riego automático',
            repositorio='javascript:alert(1)',
            etiquetas_texto=', '.join(f'e{i}' for i in range(11)),
        ),
    ).content.decode()
    assert 'Hay errores en el formulario' in html
    assert 'href="#id_nombre"' in html and 'href="#id_repositorio"' in html
    assert 'Como máximo 10 etiquetas' in html
    assert Proyecto.objects.count() == 1


@pytest.mark.parametrize(
    'texto, esperado',
    [
        ('', []),
        (' , ,', []),
        ('a,b', ['a', 'b']),
        ('Wifi, wifi ,WIFI', ['Wifi']),
        ('  bajo   consumo ', ['bajo consumo']),
    ],
)
def test_separar_etiquetas(texto, esperado):
    assert separar_etiquetas(texto) == esperado


@pytest.mark.parametrize(
    'texto, esperado',
    [
        ('### Idea\n\n#### Detalle', ['<h3>Idea</h3>', '<h4>Detalle</h4>']),
        ('# Uno\n\n## Dos', ['<h3>Uno</h3>', '<h4>Dos</h4>']),
        ('## A\n\n###### Muy abajo', ['<h3>A</h3>', '<h6>Muy abajo</h6>']),  # Tope en h6
        ('    <h1>en código</h1>\n\n### Real', ['&lt;h1&gt;en código&lt;/h1&gt;', '<h3>Real</h3>']),
    ],
)
def test_titulos_del_markdown_sin_saltos(texto, esperado):
    from core.textos import markdown_a_html

    html = markdown_a_html(texto)
    for parte in esperado:
        assert parte in html


@pytest.mark.parametrize('pestana', ['', 'archivos/'])
def test_pestanas_en_consultas_acotadas(
    cliente_admin, riego, pestana, django_assert_max_num_queries
):
    # Sesión, usuario, proyecto y sus prefetch: el proyecto se consulta una sola vez. Desde la
    # iteración 8, el Resumen trae también los materiales y sus precios (PRY-6). Desde la 12, sin
    # portada elegida, también su primera foto (D-062).
    with django_assert_max_num_queries(8):
        cliente_admin.get(f'/proyectos/{riego.pk}/{pestana}')
