"""El artículo del blog de un proyecto (BLG-1…4, D-030).

`armar()` reúne lo que entra en el artículo; las plantillas de proyectos/articulo/ lo muestran
como vista previa y lo exportan. Entra solo lo publicable (BLG-2):
- del proyecto: nombre, resumen, etiquetas, descripción, objetivos con su resultado y materiales
  (componente, cantidad y para qué). Nunca precios, tiendas ni enlaces de compra;
- de la bitácora: las entradas marcadas publicables, de la más antigua a la más nueva,
  agrupadas por tipo, con sus fotos publicables;
- fotos: la portada y las demás fotos del proyecto, si son publicables.
Las tareas, las notas de los materiales y los archivos que no son fotos no entran.
"""

from dataclasses import dataclass, field

from django.db.models import Prefetch
from django.utils import timezone
from django.utils.text import slugify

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
