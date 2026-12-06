"""Iteración 2: adjuntos revisados por contenido y entregados solo con sesión (D-017)."""

import io
import zipfile

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import transaction
from PIL import Image

from archivos.models import Adjunto
from archivos.revision import (
    DESCARGA,
    IMAGEN,
    LADO_MAXIMO,
    PDF,
    ArchivoRechazado,
    revisar,
)
from archivos.servicios import crear_adjunto
from inventario.models import Categoria, Componente

MB = 1024 * 1024
MAXIMO = 50 * MB


def imagen(formato='JPEG', tamano=(600, 400), exif=True, modo='RGB'):
    datos = io.BytesIO()
    extra = {}
    if exif:
        marcas = Image.Exif()
        marcas[0x0112] = 6  # Orientación: girada 90°
        marcas[0x8825] = {2: (33.0, 26.0, 0.0)}  # GPS
        extra['exif'] = marcas.tobytes()
    Image.new(modo, tamano, 'red').save(datos, format=formato, **extra)
    return datos.getvalue()


def zip_valido():
    datos = io.BytesIO()
    with zipfile.ZipFile(datos, 'w') as z:
        z.writestr('circuito.fz', '<module/>')
    return datos.getvalue()


def revisar_bytes(contenido, nombre):
    return revisar(io.BytesIO(contenido), nombre, len(contenido), MAXIMO)


# --- Revisión por contenido (Python puro) ---


@pytest.mark.parametrize(
    'formato,nombre', [('JPEG', 'f.jpg'), ('PNG', 'f.png'), ('WEBP', 'f.webp')]
)
def test_imagen_sin_exif_y_derecha(formato, nombre):
    r = revisar_bytes(imagen(formato), nombre)
    salida = Image.open(io.BytesIO(r.contenido))
    assert r.forma == IMAGEN
    assert dict(salida.getexif()) == {}  # Sin GPS ni ningún otro dato EXIF (DOC-3)
    assert salida.size == (400, 600)  # Orientación aplicada
    assert max(Image.open(io.BytesIO(r.miniatura)).size) == 480


def test_extension_de_la_imagen_es_la_de_su_contenido():
    r = revisar_bytes(imagen('PNG'), 'foto.jpg')  # Un PNG con nombre .jpg
    assert (r.extension, r.tipo_contenido) == ('png', 'image/png')


def test_jpeg_se_guarda_como_jpg():
    assert revisar_bytes(imagen('JPEG', exif=False), 'f.jpeg').extension == 'jpg'


def test_png_conserva_su_transparencia():
    r = revisar_bytes(imagen('PNG', modo='RGBA', exif=False), 'f.png')
    assert Image.open(io.BytesIO(r.contenido)).mode == 'RGBA'


def test_imagen_grande_se_reduce():
    r = revisar_bytes(imagen('PNG', tamano=(LADO_MAXIMO * 2, 100), exif=False), 'f.png')
    assert Image.open(io.BytesIO(r.contenido)).size[0] == LADO_MAXIMO


def test_bomba_de_descompresion_rechazada(monkeypatch):
    monkeypatch.setattr('archivos.revision.PIXELES_MAXIMOS', 1000)
    with pytest.raises(ArchivoRechazado, match='demasiado grande'):
        revisar_bytes(imagen('PNG', tamano=(100, 100), exif=False), 'f.png')


@pytest.mark.parametrize(
    'contenido,nombre',
    [
        (b'<script>alert(1)</script>', 'foto.jpg'),  # Disfrazado de imagen
        (b'MZ\x90\x00 ejecutable', 'manual.pdf'),
        (b'no es un zip', 'circuito.fzz'),
        (b'binario\x00\x01', 'sketch.ino'),
        (b'\xff\xfe latin1 \xe9', 'notas.txt'),
        (b'<html>sin svg</html>', 'dibujo.svg'),
    ],
)
def test_contenido_que_no_coincide_rechazado(contenido, nombre):
    with pytest.raises(ArchivoRechazado):
        revisar_bytes(contenido, nombre)


def test_gif_con_extension_de_imagen_rechazado():
    datos = io.BytesIO()
    Image.new('RGB', (10, 10)).save(datos, format='GIF')
    with pytest.raises(ArchivoRechazado, match='JPG, PNG o WebP'):
        revisar_bytes(datos.getvalue(), 'f.png')


@pytest.mark.parametrize('nombre', ['programa.exe', 'pagina.html', 'sin_extension', 'f.php.'])
def test_extension_no_aceptada(nombre):
    with pytest.raises(ArchivoRechazado, match='no se acepta'):
        revisar_bytes(b'hola', nombre)


def test_tamano_maximo_y_vacio():
    with pytest.raises(ArchivoRechazado, match='50 MB'):
        revisar(io.BytesIO(b'x'), 'a.txt', MAXIMO + 1, MAXIMO)
    with pytest.raises(ArchivoRechazado, match='vacío'):
        revisar_bytes(b'', 'a.txt')


@pytest.mark.parametrize(
    'contenido,nombre,forma,extension',
    [
        (b'%PDF-1.7\n...', 'Manual.PDF', PDF, 'pdf'),
        (zip_valido(), 'circuito.fzz', DESCARGA, 'fzz'),
        (zip_valido(), 'proyecto.zip', DESCARGA, 'zip'),
        ('void setup() {} // ñandú'.encode(), 'blink.ino', DESCARGA, 'ino'),
        (b'print(1)', 'prueba.py', DESCARGA, 'py'),
        (b'(kicad_pcb (version 2024))', 'placa.kicad_pcb', DESCARGA, 'kicad_pcb'),
        (b'<svg xmlns="http://www.w3.org/2000/svg"/>', 'pinout.svg', DESCARGA, 'svg'),
    ],
)
def test_formatos_aceptados(contenido, nombre, forma, extension):
    r = revisar_bytes(contenido, nombre)
    assert (r.forma, r.extension, r.contenido) == (forma, extension, None)


# --- Modelo, guardado y entrega ---


@pytest.fixture
def componente(db):
    return Componente.objects.create(
        nombre='ESP32-C3', categoria=Categoria.objects.get(nombre='ESP32')
    )


def subido(contenido, nombre):
    return SimpleUploadedFile(nombre, contenido)


def test_crear_adjunto_guarda_con_nombre_generado(componente, settings):
    a = crear_adjunto(
        subido(imagen(), '../../casa de Gabo.jpg'),
        componente=componente,
        titulo='Pinout',
        texto_alternativo='Pines del ESP32-C3',
    )
    assert a.archivo.name.startswith('adjuntos/')
    assert 'casa' not in a.archivo.name and '..' not in a.archivo.name
    assert a.archivo.name.endswith('.jpg')
    ruta = settings.MEDIA_ROOT / a.archivo.name
    assert ruta.is_file()
    assert oct(ruta.stat().st_mode & 0o777) == '0o640'
    assert a.miniatura and a.nombre_descarga == 'pinout.jpg'


def test_adjunto_sin_dueno_rechazado_sin_dejar_archivos(db, settings):
    with pytest.raises(ValidationError):
        crear_adjunto(subido(b'%PDF-1.4', 'm.pdf'), titulo='Huérfano')
    assert not Adjunto.objects.exists()
    assert not (settings.MEDIA_ROOT / 'adjuntos').exists()


def test_borrado_revertido_conserva_sus_archivos(componente, settings):
    a = crear_adjunto(subido(imagen(), 'f.jpg'), componente=componente, titulo='Foto')
    rutas = [settings.MEDIA_ROOT / a.archivo.name, settings.MEDIA_ROOT / a.miniatura.name]
    pk = a.pk  # delete() deja a.pk en None
    with pytest.raises(RuntimeError), transaction.atomic():
        a.delete()
        raise RuntimeError  # La transacción se revierte: la fila vuelve
    assert Adjunto.objects.filter(pk=pk).exists()
    assert all(r.exists() for r in rutas)


# serialized_rollback (iteración 13): otro test transaccional pudo vaciar la base antes.
@pytest.mark.django_db(transaction=True, serialized_rollback=True)
def test_borrar_adjunto_confirmado_borra_sus_archivos(settings):
    c = Componente.objects.create(nombre='X', categoria=Categoria.objects.get(nombre='ESP32'))
    a = crear_adjunto(subido(imagen(), 'f.jpg'), componente=c, titulo='Foto')
    rutas = [settings.MEDIA_ROOT / a.archivo.name, settings.MEDIA_ROOT / a.miniatura.name]
    a.delete()
    assert not any(r.exists() for r in rutas)


def test_entrega_exige_sesion(client, componente):
    a = crear_adjunto(subido(b'%PDF-1.4', 'm.pdf'), componente=componente, titulo='Manual')
    for url in (a.get_absolute_url(), a.url_descarga()):
        assert client.get(url).status_code == 302


def test_media_no_es_publico(client, cliente_admin, componente):
    a = crear_adjunto(subido(b'%PDF-1.4', 'm.pdf'), componente=componente, titulo='Manual')
    assert cliente_admin.get(f'/media/{a.archivo.name}').status_code == 404


def test_pdf_se_muestra(cliente_admin, componente):
    a = crear_adjunto(subido(b'%PDF-1.4', 'm.pdf'), componente=componente, titulo='Manual ESP32')
    r = cliente_admin.get(a.get_absolute_url())
    assert r['Content-Type'] == 'application/pdf'
    assert r['Content-Disposition'].startswith('inline')
    assert 'manual-esp32.pdf' in r['Content-Disposition']
    assert r['Cache-Control'] == 'no-store'
    assert r['X-Content-Type-Options'] == 'nosniff'
    assert b''.join(r.streaming_content) == b'%PDF-1.4'


def test_svg_siempre_se_descarga(cliente_admin, componente):
    svg = b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'
    a = crear_adjunto(subido(svg, 'p.svg'), componente=componente, titulo='Pinout')
    r = cliente_admin.get(a.get_absolute_url())
    assert r['Content-Disposition'].startswith('attachment')


def test_descargar_y_miniatura(cliente_admin, componente):
    a = crear_adjunto(subido(imagen(), 'f.jpg'), componente=componente, titulo='Foto')
    assert cliente_admin.get(a.url_descarga())['Content-Disposition'].startswith('attachment')
    r = cliente_admin.get(a.url_miniatura())
    assert r['Content-Type'] == 'image/webp'


def test_sin_miniatura_es_404(cliente_admin, componente):
    a = crear_adjunto(subido(b'%PDF-1.4', 'm.pdf'), componente=componente, titulo='Manual')
    assert a.url_miniatura() == ''
    assert cliente_admin.get(f'/archivos/{a.pk}/miniatura/').status_code == 404


def test_solo_get(cliente_admin, componente):
    a = crear_adjunto(subido(b'%PDF-1.4', 'm.pdf'), componente=componente, titulo='Manual')
    assert cliente_admin.post(a.get_absolute_url()).status_code == 405


def test_admin_no_sube_y_enlaza_por_la_vista(cliente_admin, componente):
    a = crear_adjunto(subido(b'%PDF-1.4', 'm.pdf'), componente=componente, titulo='Manual')
    assert cliente_admin.get('/admin/archivos/adjunto/add/').status_code == 403
    html = cliente_admin.get(f'/admin/archivos/adjunto/{a.pk}/change/').content.decode()
    assert f'href="/archivos/{a.pk}/"' in html


def test_componente_con_adjuntos_no_se_borra(componente):
    from django.db.models import ProtectedError

    crear_adjunto(subido(b'%PDF-1.4', 'm.pdf'), componente=componente, titulo='Manual')
    with pytest.raises(ProtectedError):
        componente.delete()
