"""La ayuda (P11, D-068): temas en Markdown, en core/textos_ayuda/NN-slug.md.

Cada archivo empieza con «# Título»; su primer párrafo de texto (no un título ni una lista) es
el resumen. El número ordena los temas
y no forma parte de la dirección (/ayuda/<slug>/). Se leen una vez y quedan en memoria: cambian
solo con el código. El buscador general también busca aquí (core.busqueda).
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

    def get_absolute_url(self):
        return f'/ayuda/{self.slug}/'


def _plano(texto):
    """Sin tildes ni mayúsculas, como la búsqueda en la base (core.listas.contiene). Mantiene el
    largo (solo quita marcas combinadas de letras que se descomponen en dos)."""
    descompuesto = unicodedata.normalize('NFD', texto)
    return ''.join(c for c in descompuesto if not unicodedata.combining(c)).casefold()


@cache
def temas():
    lista = []
    for archivo in sorted(CARPETA.glob('*.md')):
        if not (m := ARCHIVO.match(archivo.name)):
            continue
        primera, _, texto = archivo.read_text(encoding='utf-8').partition('\n')
        texto = texto.strip()
        parrafos = (p for p in texto.split('\n\n') if not p.startswith(('#', '-', '1.')))
        resumen = MARCAS.sub('', next(parrafos, '')).replace('\n', ' ')
        lista.append(Tema(m['slug'], primera.removeprefix('# ').strip(), resumen, texto))
    return tuple(lista)


def tema(slug):
    return next((t for t in temas() if t.slug == slug), None)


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
    buscado = _plano(' '.join(texto.split()))
    if not buscado:
        return []
    en_titulo, en_texto = [], []
    for t in temas():
        plano = _plano(t.texto)
        if buscado in _plano(t.titulo):
            en_titulo.append((t, t.resumen))
        elif buscado in plano:
            en_texto.append((t, _fragmento(t.texto, plano, buscado)))
    return en_titulo + en_texto
