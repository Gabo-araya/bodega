"""El artículo del blog de un proyecto (BLG-1…4, D-030).

`armar()` reúne lo que entra en el artículo; las plantillas de proyectos/articulo/ lo muestran
como vista previa y lo exportan. Entra solo lo publicable (BLG-2):
- del proyecto: nombre, resumen, etiquetas, descripción, objetivos con su resultado y materiales
  (componente, cantidad y para qué). Nunca precios, tiendas ni enlaces de compra;
- de la bitácora: las entradas marcadas publicables, de la más antigua a la más nueva,
  agrupadas por tipo, con sus fotos publicables;
- fotos: la portada y las demás fotos del proyecto, si son publicables.
Las tareas, las notas de los materiales y los archivos que no son fotos no entran.

`exportar()` arma el .zip (BLG-1, BLG-3, D-030): articulo.md (Markdown con front matter),
articulo.html (el mismo artículo, con la plantilla de la vista previa), articulo.css (lo mínimo
para leerlo por sí solo), codigo.css y las fotos en
imagenes/, enlazadas con rutas relativas. Las fotos ya se guardaron sin metadatos (D-017).
"""

import json
import shutil
import tempfile
import zipfile
from dataclasses import dataclass, field

from django.db.models import Prefetch
from django.template.loader import render_to_string
from django.utils import dateformat, timezone
from django.utils.text import slugify

from core.textos import correr_titulos_markdown, css_del_codigo
from proyectos.models import EntradaBitacora, Material, Proyecto, TipoEntrada

# El orden de las secciones del artículo, con su título.
SECCIONES = [
    (TipoEntrada.AVANCE, 'Cómo avanzó'),
    (TipoEntrada.ERROR, 'Lo que salió mal'),
    (TipoEntrada.ACIERTO, 'Lo que salió bien'),
    (TipoEntrada.APRENDIZAJE, 'Lo que aprendí'),
    (TipoEntrada.DECISION, 'Decisiones'),
    (TipoEntrada.NOTA, 'Notas'),
]


def consulta():
    """Proyectos con todo lo que necesita armar(), en un número fijo de consultas."""
    return Proyecto.objects.select_related('portada').prefetch_related(
        'etiquetas',
        'objetivos',
        Prefetch('materiales', queryset=Material.objects.select_related('componente')),
        Prefetch(
            'bitacora',
            queryset=EntradaBitacora.objects.order_by('fecha', 'pk').prefetch_related('adjuntos'),
        ),
        'adjuntos',
    )


def nombre_imagen(adjunto):
    """Nombre del archivo en la exportación: legible y único (D-030)."""
    return f'{slugify(adjunto.titulo) or "imagen"}-{adjunto.pk}.{adjunto.extension}'


@dataclass
class Imagen:
    adjunto: object
    src: str  # Dónde se ve: en Bodega, su URL; en la exportación, imagenes/<nombre>

    @property
    def alt(self):
        return self.adjunto.texto_alternativo

    @property
    def titulo(self):
        return self.adjunto.titulo


@dataclass
class Entrada:
    entrada: EntradaBitacora
    imagenes: list


@dataclass
class Articulo:
    proyecto: Proyecto
    fecha: object
    portada: Imagen | None
    objetivos: list
    materiales: list
    secciones: list  # [(título, [Entrada])], solo las que tienen entradas
    galeria: list
    entradas_fuera: int  # Lo que no entra por no ser publicable, para avisarlo
    fotos_fuera: int
    portada_fuera: bool = False
    imagenes: list = field(default_factory=list)  # Todas, para exportarlas

    @property
    def etiquetas(self):
        return [e.nombre for e in self.proyecto.etiquetas.all()]

    @property
    def entradas_dentro(self):
        return sum(len(entradas) for _, entradas in self.secciones)

    @property
    def vacio(self):
        return not (self.proyecto.descripcion or self.objetivos or self.secciones)


def _publicables(adjuntos):
    return [a for a in adjuntos if a.es_imagen and a.publicable]


def armar(proyecto, src=None):
    """El artículo de `proyecto` (traído con consulta()). `src(adjunto)` da la ruta de cada
    imagen; por defecto, su URL en Bodega."""
    src = src or (lambda a: a.get_absolute_url())
    imagenes = []

    def imagen(adjunto):
        i = Imagen(adjunto, src(adjunto))
        imagenes.append(i)
        return i

    fotos = [a for a in proyecto.adjuntos.all() if a.es_imagen]
    portada = proyecto.portada if proyecto.portada and proyecto.portada.publicable else None
    entradas = list(proyecto.bitacora.all())
    por_tipo = {tipo: [] for tipo, _ in SECCIONES}
    fotos_fuera = sum(not a.publicable for a in fotos)
    for e in entradas:
        if e.publicable:
            por_tipo[e.tipo].append(Entrada(e, [imagen(a) for a in _publicables(e.adjuntos.all())]))
            fotos_fuera += sum(a.es_imagen and not a.publicable for a in e.adjuntos.all())

    return Articulo(
        proyecto=proyecto,
        fecha=timezone.localdate(),
        portada=imagen(portada) if portada else None,
        objetivos=list(proyecto.objetivos.all()),
        materiales=list(proyecto.materiales.all()),
        secciones=[(titulo, por_tipo[tipo]) for tipo, titulo in SECCIONES if por_tipo[tipo]],
        galeria=[imagen(a) for a in _publicables(fotos) if a != portada],
        entradas_fuera=sum(not e.publicable for e in entradas),
        fotos_fuera=fotos_fuera,
        portada_fuera=bool(proyecto.portada) and portada is None,
        imagenes=imagenes,
    )


# --- Exportación (BLG-1, BLG-3, D-030) ---

CARPETA_IMAGENES = 'imagenes'
# Niveles de título del HTML exportado: el artículo es la página entera.
NIVELES_EXPORTACION = {'titulo': 1, 'seccion': 2, 'entrada': 3, 'texto': 4}
TAMANO_EN_MEMORIA = 10 * 1024 * 1024  # Más grande, el .zip se arma en /tmp


def ruta_exportada(adjunto):
    return f'{CARPETA_IMAGENES}/{nombre_imagen(adjunto)}'


def _yaml(valor):
    """Un texto o una lista en JSON, que también es YAML válido: comillas, dos puntos o saltos
    de línea en el texto no rompen el front matter."""
    return json.dumps(valor, ensure_ascii=False)


def _imagen_md(i):
    alt = i.alt.replace('[', '\\[').replace(']', '\\]')
    titulo = i.titulo.replace('"', '\\"')
    return f'![{alt}]({i.src} "{titulo}")'


def _celda(texto):
    return str(texto).replace('|', '\\|').replace('\n', ' ')


def _fecha(valor):
    return dateformat.format(timezone.localtime(valor), r'j \d\e F \d\e Y')


def markdown(articulo):
    """articulo.md: front matter genérico (title, date, tags, summary, image) y el cuerpo. Sin
    título <h1>: el título va en el front matter, como lo esperan los generadores de blogs."""
    a, p = articulo, articulo.proyecto
    lineas = [
        '---',
        f'title: {_yaml(p.nombre)}',
        f'date: {a.fecha:%Y-%m-%d}',
        f'tags: {_yaml(a.etiquetas)}',
        f'summary: {_yaml(p.resumen)}',
    ]
    if a.portada:
        lineas += [f'image: {_yaml(a.portada.src)}', f'image_alt: {_yaml(a.portada.alt)}']
    lineas += ['draft: true', '---', '']
    if a.portada:
        lineas += [_imagen_md(a.portada), '']
    if p.descripcion:
        lineas += [correr_titulos_markdown(p.descripcion.strip(), 2), '']
    if a.objetivos:
        lineas += ['## Objetivos', '']
        for o in a.objetivos:
            resultado = f'. {" ".join(o.nota_resultado.split())}' if o.nota_resultado else ''
            lineas.append(f'- **{o.get_estado_display()}:** {o.texto}{resultado}')
        lineas.append('')
    if a.materiales:
        lineas += ['## Materiales', '', '| Componente | Cantidad | Para qué |', '|---|---|---|']
        lineas += [
            f'| {_celda(m.componente.nombre)} | {m.cantidad} | {_celda(m.rol)} |'
            for m in a.materiales
        ]
        lineas.append('')
    for titulo, entradas in a.secciones:
        lineas += [f'## {titulo}', '']
        for x in entradas:
            e = x.entrada
            lineas += [f'### {e}', '', f'*{_fecha(e.fecha)}*', '']
            if e.texto_mas_que_resumen:
                lineas += [correr_titulos_markdown(e.texto.strip(), 4), '']
            for campo, nombre in (
                ('sintoma', 'Síntoma'),
                ('causa', 'Causa'),
                ('solucion', 'Solución'),
            ):
                if valor := getattr(e, campo).strip():
                    lineas += [f'**{nombre}:** {valor}', '']
            lineas += [linea for i in x.imagenes for linea in (_imagen_md(i), '')]
    if a.galeria:
        lineas += ['## Fotos', '']
        lineas += [linea for i in a.galeria for linea in (_imagen_md(i), '')]
    return '\n'.join(lineas).rstrip() + '\n'


def html(articulo):
    """articulo.html: un documento completo, con la misma plantilla que la vista previa."""
    return render_to_string(
        'proyectos/articulo/documento.html',
        {'articulo': articulo, 'niveles': NIVELES_EXPORTACION},
    )


def nombre_zip(proyecto):
    return f'{slugify(proyecto.nombre) or "proyecto"}-articulo-{timezone.localdate():%Y-%m-%d}.zip'


def exportar(proyecto):
    """El .zip del artículo de `proyecto` (traído con consulta()), listo para leer desde el
    comienzo. Hasta 10 MB se arma en memoria; más grande, en un archivo temporal que se borra
    al cerrarlo."""
    articulo = armar(proyecto, src=ruta_exportada)
    salida = tempfile.SpooledTemporaryFile(max_size=TAMANO_EN_MEMORIA)
    with zipfile.ZipFile(salida, 'w', zipfile.ZIP_DEFLATED) as zip_:
        zip_.writestr('articulo.md', markdown(articulo))
        zip_.writestr('articulo.html', html(articulo))
        zip_.writestr('articulo.css', render_to_string('proyectos/articulo/articulo.css'))
        zip_.writestr('codigo.css', css_del_codigo())
        for imagen in articulo.imagenes:
            # Las fotos ya vienen comprimidas: se guardan tal cual.
            with (
                imagen.adjunto.archivo.open('rb') as origen,
                zip_.open(
                    zipfile.ZipInfo(imagen.src, articulo.fecha.timetuple()[:6]), 'w'
                ) as destino,
            ):
                shutil.copyfileobj(origen, destino)
    salida.seek(0)
    return salida
