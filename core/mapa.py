"""El mapa del sitio (P11, D-068): las páginas a las que se llega directo, por sección.

Las de cada elemento (la ficha de un componente, las pestañas de un proyecto) se describen en
`DENTRO_DE_CADA_UNO`, sin enlace: dependen de cuál. Un test revisa que cada ruta exista y abra.
"""

from dataclasses import dataclass

from django.urls import reverse


@dataclass(frozen=True)
class Pagina:
    nombre: str
    ruta: str  # Nombre de la ruta en urls.py
    descripcion: str

    @property
    def url(self):
        return reverse(self.ruta)


@dataclass(frozen=True)
class SeccionMapa:
    nombre: str
    icono: str  # Bootstrap Icons, sin bi-
    paginas: tuple


SECCIONES = (
    SeccionMapa(
        'General',
        'house',
        (
            Pagina('Inicio', 'inicio', 'El taller en números, sus proyectos y lo pendiente.'),
            Pagina('Buscar en Bodega', 'buscar', 'En todo Bodega, también en la ayuda.'),
            Pagina('Ayuda', 'ayuda', 'Cómo funciona Bodega, por temas; con sus notas y temas.'),
            Pagina('Nuevo tema de la ayuda', 'ayuda_nuevo', 'Un tema escrito por usted.'),
            Pagina('Mapa del sitio', 'mapa', 'Esta página.'),
        ),
    ),
    SeccionMapa(
        'Inventario',
        'box-seam',
        (
            Pagina('Componentes', 'inventario:lista', 'La lista, con filtros y su foto.'),
            Pagina('Nuevo componente', 'inventario:nuevo', 'Su ficha, cantidades y enlaces.'),
            Pagina('Ubicaciones', 'inventario:ubicaciones', 'Dónde se guarda cada cosa.'),
            Pagina('Por comprar', 'por_comprar:lista', 'Lo anotado para comprar.'),
            Pagina(
                'Lista de compras de los proyectos',
                'lista_de_compras:lista',
                'Lo que falta para los materiales de los proyectos.',
            ),
            Pagina('Pedidos', 'compras:lista', 'Las compras, en camino y recibidas.'),
            Pagina('Nuevo pedido', 'compras:nuevo', 'Una compra en una tienda, con sus líneas.'),
        ),
    ),
    SeccionMapa(
        'Proyectos',
        'tools',
        (
            Pagina('Proyectos', 'proyectos:lista', 'La lista, con su portada y su estado.'),
            Pagina('Nuevo proyecto', 'proyectos:nuevo', 'Su nombre, estado y descripción.'),
            Pagina('Bitácora', 'bitacora:lista', 'Las entradas de todos los proyectos.'),
            Pagina('Nueva entrada de bitácora', 'bitacora:nueva', 'Elegir el proyecto y anotar.'),
        ),
    ),
    SeccionMapa(
        'Config',
        'gear',
        (
            Pagina('Config', 'config', 'El tema, la descarga de la base y el admin.'),
            Pagina('Categorías', 'config:categorias', 'El árbol de categorías.'),
            Pagina('Ordenar ubicaciones', 'config:ubicaciones', 'El árbol, para ordenarlo.'),
            Pagina('Tiendas', 'config:tiendas', 'Donde se compra.'),
            Pagina('Etiquetas', 'etiquetas:lista', 'Las de componentes y proyectos, juntas.'),
            Pagina(
                'Agentes de IA', 'config:agentes', 'Los tokens para que Claude Code use Bodega.'
            ),
            Pagina(
                'Historial de agentes', 'config:agentes_historial', 'Todo lo que hizo cada agente.'
            ),
        ),
    ),
)

DENTRO_DE_CADA_UNO = (
    (
        'Un componente',
        'Su ficha: cuántos hay y dónde, especificaciones, explicación, fotos y documentos, '
        'enlaces, proyectos que lo usan, equivalentes, compras y notas. Desde ahí: editar, clonar, '
        'ajustar una cantidad y anotarlo por comprar.',
    ),
    (
        'Un proyecto',
        'Sus pestañas: Resumen, Objetivos, Materiales, Bitácora, Galería, Archivos y Artículo.',
    ),
    ('Un pedido', 'Sus líneas, costos y archivos; desde ahí se edita y se recibe.'),
    (
        'Una ubicación',
        'El inventario filtrado por ella: su foto, descripción, las de adentro y todo lo que '
        'tiene. Desde ahí: editarla, agregarle fotos y agregar un componente en ella.',
    ),
    (
        'Una etiqueta',
        'Los componentes y proyectos que la llevan. Desde ahí: renombrarla, fusionarla con otra '
        'o quitarla.',
    ),
    (
        'Un archivo',
        'Una imagen se ve sobre la página; un PDF, en el navegador; un Markdown, formateado. '
        'Desde su dueño se edita o se quita.',
    ),
)
