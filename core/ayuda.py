"""La ayuda (P11, D-068): temas en Markdown, en core/textos_ayuda/NN-slug.md.

Cada archivo empieza con «# Título»; su primer párrafo de texto (no un título ni una lista) es
el resumen. El número ordena los temas
y no forma parte de la dirección (/ayuda/<slug>/). Se leen una vez y quedan en memoria: cambian
solo con el código. El buscador general también busca aquí (core.busqueda).

Iteración 15 (D-078): el usuario agrega «Mis notas» en cada tema (core.models.NotaAyuda) y escribe
temas propios (core.models.TemaPropio), que van después de los de archivo. `temas()` son solo los
de archivo; `todos()`, también los propios; `buscar()` busca en los tres.
"""

import re
import unicodedata
from dataclasses import dataclass
from functools import cache
from pathlib import Path

CARPETA = Path(__file__).parent / 'textos_ayuda'
ARCHIVO = re.compile(r'^\d+-(?P<slug>[a-z0-9-]+)\.md$')
MARCAS = re.compile(r'[#*`>_]|\[|\]\([^)]*\)')  # Lo que no se lee en un fragmento
LARGO_FRAGMENTO = 140


@dataclass(frozen=True)
class Tema:
    slug: str
    titulo: str
    resumen: str
    texto: str  # Markdown, sin el título
    propio: bool = False  # D-078: escrito por el usuario

    def get_absolute_url(self):
        return f'/ayuda/{self.slug}/'


def _plano(texto):
    """Sin tildes ni mayúsculas, como la búsqueda en la base (core.listas.contiene). Mantiene el
    largo (solo quita marcas combinadas de letras que se descomponen en dos)."""
    descompuesto = unicodedata.normalize('NFD', texto)
    return ''.join(c for c in descompuesto if not unicodedata.combining(c)).casefold()


def _resumen(texto):
    """Su primer párrafo de texto (no un título ni una lista), sin marcas."""
    parrafos = (p for p in texto.split('\n\n') if not p.startswith(('#', '-', '1.')))
    return MARCAS.sub('', next(parrafos, '')).replace('\n', ' ')


@cache
def temas():
    """Los temas de archivo, en orden."""
    lista = []
    for archivo in sorted(CARPETA.glob('*.md')):
        if not (m := ARCHIVO.match(archivo.name)):
            continue
        primera, _, texto = archivo.read_text(encoding='utf-8').partition('\n')
        texto = texto.strip()
        lista.append(Tema(m['slug'], primera.removeprefix('# ').strip(), _resumen(texto), texto))
    return tuple(lista)


def _propio(t):
    return Tema(t.slug, t.titulo, _resumen(t.texto.strip()), t.texto.strip(), propio=True)


def propios():
    """D-078: los temas del usuario, por título."""
    from core.models import TemaPropio

    return tuple(_propio(t) for t in TemaPropio.objects.all())


def todos():
    return temas() + propios()


def tema(slug):
    """El tema de archivo o propio con ese slug, o None."""
    from core.models import TemaPropio

    if (t := next((t for t in temas() if t.slug == slug), None)) is not None:
        return t
    propio = TemaPropio.objects.filter(slug=slug).first()
    return _propio(propio) if propio else None


def notas(slug):
    """D-078: «Mis notas» de un tema de archivo, o ''."""
    from core.models import NotaAyuda

    nota = NotaAyuda.objects.filter(tema=slug).first()
    return nota.texto if nota else ''


def _fragmento(texto, plano, buscado):
    """Un trozo del texto alrededor de donde aparece `buscado`, sin las marcas de Markdown."""
    legible = MARCAS.sub('', texto).replace('\n', ' ')
    legible_plano = _plano(legible)
    i = legible_plano.find(buscado)
    if i < 0:
        return legible[:LARGO_FRAGMENTO].rstrip() + '…'
    inicio = max(0, i - LARGO_FRAGMENTO // 3)
    trozo = legible[inicio : inicio + LARGO_FRAGMENTO].strip()
    return ('…' if inicio else '') + trozo + '…'


def buscar(texto):
    """Los temas donde aparece `texto` (en el título o el contenido), los del título primero.
    Devuelve [(tema, fragmento)]."""
    from core.models import NotaAyuda

    buscado = _plano(' '.join(texto.split()))
    if not buscado:
        return []
    # D-078: también en los temas propios y en las notas del usuario (una consulta cada uno).
    con_notas = dict(NotaAyuda.objects.values_list('tema', 'texto'))
    en_titulo, en_texto = [], []
    for t in todos():
        completo = f'{t.texto}\n\n{con_notas[t.slug]}' if con_notas.get(t.slug) else t.texto
        plano = _plano(completo)
        if buscado in _plano(t.titulo):
            en_titulo.append((t, t.resumen))
        elif buscado in plano:
            en_texto.append((t, _fragmento(completo, plano, buscado)))
    return en_titulo + en_texto
