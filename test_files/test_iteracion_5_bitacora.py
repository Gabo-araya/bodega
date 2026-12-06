"""Iteración 5, paso 2: pestaña Bitácora, entrada rápida, entrada completa y su página."""

import io
from datetime import datetime

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from PIL import Image

from archivos.models import Adjunto
from archivos.servicios import crear_adjunto
from core.textos import markdown_a_html
from proyectos.models import EntradaBitacora, Proyecto

pytestmark = pytest.mark.django_db


def foto(nombre='f.png'):
    datos = io.BytesIO()
    Image.new('RGB', (20, 10), 'red').save(datos, format='PNG')
    return SimpleUploadedFile(nombre, datos.getvalue())


@pytest.fixture
def riego():
    return Proyecto.objects.create(nombre='Riego')


@pytest.fixture
def entrada(riego):
    return EntradaBitacora.objects.create(
        proyecto=riego,
        tipo='error',
        titulo='El relé no conmuta',
        texto='## Qué pasó\n\nEl **ESP32** se reinicia. <script>alert(1)</script>',
        sintoma='Se reinicia al activar el relé',
        causa='Caída de tensión',
        solucion='Fuente aparte',
    )


def url(riego, resto=''):
    return f'/proyectos/{riego.pk}/bitacora/{resto}'


def test_pestana_y_lista(cliente_admin, riego, entrada):
    EntradaBitacora.objects.create(proyecto=riego, texto='Soldé los pines')
    html = cliente_admin.get(url(riego)).content.decode()
    assert 'aria-current="page">Bitácora</a>' in html
    assert 'Entrada rápida' in html
    assert html.index('Soldé los pines') < html.index('El relé no conmuta')  # Más nueva primero
    assert '<h4>Qué pasó</h4>' in html  # Bajo el <h3> de la entrada
    assert '<script>alert' not in html
    assert 'Caída de tensión' in html and 'bi-bug' in html  # BIT-5 y el tipo con ícono


def test_sin_entradas(cliente_admin, riego):
    assert 'Todavía no hay entradas' in cliente_admin.get(url(riego)).content.decode()


def test_entrada_sin_titulo_no_repite_el_texto(cliente_admin, riego):
    EntradaBitacora.objects.create(proyecto=riego, texto='Soldé los pines')
    assert cliente_admin.get(url(riego)).content.decode().count('Soldé los pines') == 1


def test_paginacion_htmx_devuelve_solo_la_lista(cliente_admin, riego):
    for i in range(12):
        EntradaBitacora.objects.create(proyecto=riego, texto=f'Entrada {i}')
    respuesta = cliente_admin.get(url(riego) + '?pagina=2', HTTP_HX_REQUEST='true')
    html = respuesta.content.decode()
    assert 'Entrada 0' in html and 'Entrada 11' not in html
    assert '<html' not in html and 'Entrada rápida' not in html
    assert 'HX-Request' in respuesta['Vary']


def test_consultas_acotadas(cliente_admin, riego, django_assert_max_num_queries):
    for i in range(5):
        e = EntradaBitacora.objects.create(proyecto=riego, texto=f'Entrada {i}')
        crear_adjunto(foto(), entrada=e, titulo='Foto', texto_alternativo='Placa')
    with django_assert_max_num_queries(8):
        cliente_admin.get(url(riego))


def test_entrada_rapida_con_foto(cliente_admin, riego):
    r = cliente_admin.post(
        url(riego),
        {
            'tipo': 'avance',
            'texto': 'Primer riego',
            'archivo': foto(),
            'texto_alternativo': 'Huerto',
        },
    )
    assert r.status_code == 302 and r['Location'] == url(riego)
    e = EntradaBitacora.objects.get()
    assert (e.tipo, e.texto, e.proyecto, e.publicable) == ('avance', 'Primer riego', riego, False)
    a = e.adjuntos.get()
    assert (a.titulo, a.tipo, a.texto_alternativo, a.forma) == (
        'Primer riego',
        'foto',
        'Huerto',
        'imagen',
    )


def test_entrada_rapida_sin_foto(cliente_admin, riego):
    r = cliente_admin.post(url(riego), {'tipo': 'nota', 'texto': 'Pedir relés'})
    assert r.status_code == 302
    assert not Adjunto.objects.exists()


@pytest.mark.parametrize(
    'datos, error',
    [
        ({'tipo': 'nota', 'texto': ''}, 'Este campo es obligatorio'),
        # Iteración 12 (D-064): una foto sin texto alternativo ya no es error (toma el título).
        (
            {
                'tipo': 'nota',
                'texto': 'x',
                'archivo': SimpleUploadedFile('a.pdf', b'%PDF-1.4\n%%EOF'),
            },
            'solo van fotos',
        ),
        ({'tipo': 'nota', 'texto': 'x', 'archivo': SimpleUploadedFile('a.png', b'no')}, 'archivo'),
    ],
)
def test_entrada_rapida_errores_no_guardan_nada(cliente_admin, riego, datos, error):
    if datos.get('archivo') == 'foto':
        datos['archivo'] = foto()
    r = cliente_admin.post(url(riego), datos)
    assert r.status_code == 200
    html = r.content.decode()
    assert error in html
    assert 'vuelva a elegirla' in html if 'archivo' in datos else True
    assert not EntradaBitacora.objects.exists() and not Adjunto.objects.exists()


def test_entrada_rapida_foto_demasiado_grande(cliente_admin, riego, settings):
    settings.ADJUNTOS_TAMANO_MAXIMO = 10  # Más chico que la foto
    settings.FILE_UPLOAD_MAX_MEMORY_SIZE = 5  # Que pase por el disco, como una grande de verdad
    r = cliente_admin.post(url(riego), {'tipo': 'nota', 'texto': 'x', 'archivo': foto()})
    assert 'pesa más de' in r.content.decode()
    assert not EntradaBitacora.objects.exists()


def test_entrada_rapida_todo_o_nada(cliente_admin, riego, monkeypatch):
    """Si la foto no se puede guardar, la entrada tampoco queda."""
    from django.core.exceptions import ValidationError

    def falla(*args, **kwargs):
        raise ValidationError('Falló al guardar la foto.')

    monkeypatch.setattr('proyectos.formularios.crear_adjunto', falla)
    r = cliente_admin.post(
        url(riego), {'tipo': 'nota', 'texto': 'x', 'archivo': foto(), 'texto_alternativo': 'y'}
    )
    assert 'Falló al guardar la foto.' in r.content.decode()
    assert not EntradaBitacora.objects.exists()


def test_pagina_de_la_entrada(cliente_admin, riego, entrada):
    crear_adjunto(foto(), entrada=entrada, titulo='Osciloscopio', texto_alternativo='Caída')
    html = cliente_admin.get(url(riego, f'{entrada.pk}/')).content.decode()
    assert '<h1 class="h3 mb-1">El relé no conmuta</h1>' in html
    assert '<h2>Qué pasó</h2>' in html  # Bajo el <h1>, sin saltos
    assert 'Fuente aparte' in html and 'Osciloscopio' in html
    assert f'/proyectos/{riego.pk}/bitacora/{entrada.pk}/adjuntos/nuevo/' in html
    assert f'href="/proyectos/{riego.pk}/bitacora/"' in html  # Miga de la bitácora


def test_entrada_de_otro_proyecto_da_404(cliente_admin, entrada):
    otro = Proyecto.objects.create(nombre='Otro')
    for resto in ('', 'editar/', 'quitar/', 'adjuntos/nuevo/'):
        assert cliente_admin.get(url(otro, f'{entrada.pk}/{resto}')).status_code == 404


def test_agregar_archivo_a_la_entrada(cliente_admin, riego, entrada):
    r = cliente_admin.post(
        url(riego, f'{entrada.pk}/adjuntos/nuevo/'),
        {'archivo': foto(), 'titulo': 'Placa', 'tipo': 'foto', 'texto_alternativo': 'Placa'},
    )
    assert r['Location'] == url(riego, f'{entrada.pk}/#adjuntos')
    a = entrada.adjuntos.get()
    # Editar y quitar el adjunto vuelven a la entrada.
    assert 'Bitácora' in cliente_admin.get(f'/archivos/{a.pk}/editar/').content.decode()
    r = cliente_admin.post(f'/archivos/{a.pk}/quitar/')
    assert r['Location'] == url(riego, f'{entrada.pk}/#adjuntos')


def test_entrada_completa_nueva(cliente_admin, riego):
    assert cliente_admin.get(url(riego, 'nueva/')).status_code == 200
    r = cliente_admin.post(
        url(riego, 'nueva/'),
        {
            'fecha': '2026-11-30T21:15',
            'tipo': 'error',
            'titulo': 'Brownout',
            'texto': 'Se reinicia',
            'sintoma': 'Reinicio',
            'causa': '',
            'solucion': '',
            'publicable': 'on',
        },
    )
    e = EntradaBitacora.objects.get()
    assert r['Location'] == e.get_absolute_url()
    assert timezone.localtime(e.fecha).replace(tzinfo=None) == datetime(2026, 11, 30, 21, 15)
    assert e.publicable and e.sintoma == 'Reinicio'


def test_editar_entrada(cliente_admin, riego, entrada):
    html = cliente_admin.get(url(riego, f'{entrada.pk}/editar/')).content.decode()
    assert 'type="datetime-local"' in html
    assert timezone.localtime(entrada.fecha).strftime('%Y-%m-%dT%H:%M') in html
    r = cliente_admin.post(
        url(riego, f'{entrada.pk}/editar/'),
        {'fecha': '2026-12-01T10:00', 'tipo': 'acierto', 'titulo': '', 'texto': 'Funcionó',
         'sintoma': 'x', 'causa': '', 'solucion': ''},
    )  # fmt: skip
    assert 'tipo «Error»' in r.content.decode()  # Síntoma en un acierto: no
    entrada.refresh_from_db()
    assert entrada.tipo == 'error'


def test_quitar_entrada_con_sus_archivos(
    cliente_admin, riego, entrada, django_capture_on_commit_callbacks
):
    a = crear_adjunto(foto(), entrada=entrada, titulo='Foto', texto_alternativo='x')
    ruta = a.archivo.path
    assert 'su archivo' in cliente_admin.get(url(riego, f'{entrada.pk}/quitar/')).content.decode()
    with django_capture_on_commit_callbacks(execute=True):
        r = cliente_admin.post(url(riego, f'{entrada.pk}/quitar/'))
    assert r['Location'] == url(riego)
    assert not EntradaBitacora.objects.exists() and not Adjunto.objects.exists()
    import os

    assert not os.path.exists(ruta)


def test_exige_sesion(client, riego, entrada):
    for resto in ('', 'nueva/', f'{entrada.pk}/', f'{entrada.pk}/editar/', f'{entrada.pk}/quitar/'):
        assert client.get(url(riego, resto)).status_code == 302
    assert client.post(url(riego), {'tipo': 'nota', 'texto': 'x'}).status_code == 302
    assert EntradaBitacora.objects.count() == 1


def test_markdown_con_nivel():
    assert markdown_a_html('# A\n\n## B', 2) == '<h2>A</h2>\n<h3>B</h3>'
    assert markdown_a_html('# A', 4) == '<h4>A</h4>'
