"""Revisión de un archivo subido, por su contenido y no solo por su extensión (SEG-4, D-017).

Python puro: no depende de Django, para probarlo solo.

- Imágenes (JPG, PNG, WebP): Pillow las abre y las vuelve a guardar desde cero. Así se pierden
  los metadatos EXIF (la ubicación GPS de la casa, DOC-3), se aplica la orientación de la foto y
  cualquier cosa escondida en el archivo original. Se genera una miniatura WebP.
- PDF: debe empezar como un PDF. Se guarda tal cual.
- Solo descarga: SVG, Fritzing, KiCad, ZIP y texto (también Markdown, D-059, que además se lee
  formateado en archivos.views.leer, D-061). Se revisa que el
  contenido sea lo que dice la extensión (ZIP de verdad, texto UTF-8 sin bytes nulos). Nunca se
  muestran en la página.
"""

import codecs
import io
import warnings
from dataclasses import dataclass

from PIL import Image, ImageOps, UnidentifiedImageError

# Formas de mostrar un archivo.
IMAGEN = 'imagen'
PDF = 'pdf'
DESCARGA = 'descarga'

LADO_MAXIMO = 4096  # Píxeles: las fotos más grandes se reducen (una foto de celular cabe entera)
LADO_MINIATURA = 480  # Píxeles
PIXELES_MAXIMOS = 80_000_000  # Contra bombas de descompresión: una imagen enorme en pocos bytes
TROZO = (
    1024 * 1024
)  # Lectura por partes: nunca un archivo de 50 MB entero en memoria si no hace falta

# extensión: formato de Pillow y tipo MIME
IMAGENES = {
    'jpg': ('JPEG', 'image/jpeg'),
    'jpeg': ('JPEG', 'image/jpeg'),
    'png': ('PNG', 'image/png'),
    'webp': ('WEBP', 'image/webp'),
}
FORMATO_A_EXTENSION = {'JPEG': 'jpg', 'PNG': 'png', 'WEBP': 'webp'}
# D-087: los únicos lectores de Pillow que tocan lo subido; los demás formatos ni se interpretan.
FORMATOS_DE_PILLOW = tuple(FORMATO_A_EXTENSION)
ZIP = {'zip', 'fzz'}  # Un .fzz de Fritzing es un ZIP
TEXTO = {'ino', 'py', 'txt', 'md', 'svg'}  # md: Markdown (D-059); se lee formateado (D-061)
PREFIJO_KICAD = 'kicad_'  # .kicad_pcb, .kicad_sch, .kicad_pro…: texto

EXTENSIONES_ACEPTADAS = sorted(
    [*IMAGENES, 'pdf', *ZIP, *TEXTO, 'kicad_pcb', 'kicad_sch', 'kicad_pro', 'kicad_sym']
)


class ArchivoRechazado(Exception):
    """El mensaje está escrito para el usuario."""


@dataclass(frozen=True)
class ArchivoRevisado:
    forma: str  # IMAGEN, PDF o DESCARGA
    extension: str  # La del archivo que se guarda (en las imágenes, la de su contenido real)
    tipo_contenido: str  # MIME con que se entrega
    tamano: int  # Bytes del archivo que se guarda
    contenido: bytes | None  # Imágenes: el archivo reprocesado. Los demás se guardan tal cual
    miniatura: bytes | None


def extension_de(nombre):
    if '.' not in nombre:
        return ''
    return nombre.rsplit('.', 1)[1].lower()


def revisar(archivo, nombre, tamano, tamano_maximo):
    """Revisa un archivo (objeto con read() y seek()) y dice cómo guardarlo y entregarlo."""
    if tamano > tamano_maximo:
        megas = tamano_maximo // (1024 * 1024)
        raise ArchivoRechazado(f'El archivo pesa más de {megas} MB.')
    if tamano == 0:
        raise ArchivoRechazado('El archivo está vacío.')

    extension = extension_de(nombre)
    archivo.seek(0)
    if extension in IMAGENES:
        return _revisar_imagen(archivo)
    if extension == 'pdf':
        _exigir_inicio(archivo, (b'%PDF-',), 'no es un PDF válido')
        return ArchivoRevisado(PDF, 'pdf', 'application/pdf', tamano, None, None)
    if extension in ZIP:
        _exigir_inicio(archivo, (b'PK\x03\x04',), f'no es un archivo .{extension} válido')
        return ArchivoRevisado(DESCARGA, extension, 'application/zip', tamano, None, None)
    if extension in TEXTO or extension.startswith(PREFIJO_KICAD):
        _exigir_texto(archivo)
        if extension == 'svg':
            _exigir_svg(archivo)
            # Un SVG puede traer código: solo se descarga, nunca se muestra (D-017).
            return ArchivoRevisado(DESCARGA, 'svg', 'image/svg+xml', tamano, None, None)
        return ArchivoRevisado(DESCARGA, extension, 'text/plain; charset=utf-8', tamano, None, None)

    aceptadas = ', '.join(f'.{e}' for e in EXTENSIONES_ACEPTADAS)
    raise ArchivoRechazado(f'Ese tipo de archivo no se acepta. Se aceptan: {aceptadas}.')


def _exigir_inicio(archivo, firmas, problema):
    archivo.seek(0)
    inicio = archivo.read(8)
    if not inicio.startswith(firmas):
        raise ArchivoRechazado(f'El contenido {problema}.')


def _exigir_texto(archivo):
    """Texto UTF-8 sin bytes nulos, leído por partes."""
    archivo.seek(0)
    decodificador = codecs.getincrementaldecoder('utf-8')()
    try:
        while trozo := archivo.read(TROZO):
            if b'\x00' in trozo:
                raise ArchivoRechazado('El contenido no es texto: parece un archivo binario.')
            decodificador.decode(trozo)
        decodificador.decode(b'', final=True)
    except UnicodeDecodeError:
        raise ArchivoRechazado('El texto debe estar en UTF-8.') from None


def _exigir_svg(archivo):
    archivo.seek(0)
    if b'<svg' not in archivo.read(64 * 1024).lower():
        raise ArchivoRechazado('El contenido no es un SVG.')


def _revisar_imagen(archivo):
    Image.MAX_IMAGE_PIXELS = PIXELES_MAXIMOS
    try:
        with warnings.catch_warnings():
            # Pillow avisa antes de llegar al doble del máximo: también se rechaza.
            warnings.simplefilter('error', Image.DecompressionBombWarning)
            with Image.open(archivo, formats=FORMATOS_DE_PILLOW) as imagen:
                formato = imagen.format
                if formato not in FORMATO_A_EXTENSION:
                    raise ArchivoRechazado('La imagen debe ser JPG, PNG o WebP.')
                imagen.load()
                imagen = ImageOps.exif_transpose(imagen)  # La foto queda derecha
                imagen.thumbnail((LADO_MAXIMO, LADO_MAXIMO))
                contenido = _guardar(imagen, formato)
                miniatura = imagen.copy()
                miniatura.thumbnail((LADO_MINIATURA, LADO_MINIATURA))
                bytes_miniatura = _guardar(miniatura, 'WEBP')
    except (Image.DecompressionBombError, Image.DecompressionBombWarning):
        raise ArchivoRechazado('La imagen es demasiado grande.') from None
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError):
        problema = 'El contenido no es una imagen válida: debe ser JPG, PNG o WebP.'
        raise ArchivoRechazado(problema) from None

    extension = FORMATO_A_EXTENSION[formato]
    tipo = IMAGENES[extension][1]
    return ArchivoRevisado(IMAGEN, extension, tipo, len(contenido), contenido, bytes_miniatura)


def _guardar(imagen, formato):
    """Guarda una imagen nueva: sin EXIF, XMP ni comentarios del original."""
    if formato == 'JPEG' and imagen.mode not in ('RGB', 'L'):
        imagen = imagen.convert('RGB')
    elif imagen.mode not in ('RGB', 'RGBA', 'L', 'LA'):
        imagen = imagen.convert('RGBA')
    salida = io.BytesIO()
    opciones = {'JPEG': {'quality': 90}, 'WEBP': {'quality': 85}, 'PNG': {'optimize': True}}
    imagen.save(salida, format=formato, **opciones.get(formato, {}))
    return salida.getvalue()
