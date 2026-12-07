"""Config (D-052, D-054): la página y los catálogos que se editan ahí."""

from django.urls import path
from django.views.generic import RedirectView

from agentes import config as agentes
from compras import config as tiendas
from inventario import config as arboles

app_name = 'config'


def _ordenar(catalogo):
    """El árbol y ordenarlo."""
    return [
        path(f'{catalogo}/', arboles.lista, {'catalogo': catalogo}, name=catalogo),
        path(
            f'{catalogo}/ordenar/',
            arboles.ordenar,
            {'catalogo': catalogo},
            name=f'{catalogo}_ordenar',
        ),
    ]


def _nodos(catalogo, singular):
    """Crear, editar y quitar un nodo; los nombres siguen inventario.config.RUTA."""
    return [
        path(
            f'{catalogo}/nueva/', arboles.editar, {'catalogo': catalogo}, name=f'{singular}_nueva'
        ),
        path(f'{catalogo}/<int:pk>/', arboles.editar, {'catalogo': catalogo}, name=f'{singular}'),
        path(
            f'{catalogo}/<int:pk>/quitar/',
            arboles.quitar,
            {'catalogo': catalogo},
            name=f'{singular}_quitar',
        ),
    ]


def _antes(ruta, nombre):
    """Una dirección vieja que lleva a la nueva (con su consulta, p. ej. `?padre=`)."""
    return path(ruta, RedirectView.as_view(pattern_name=nombre, query_string=True, permanent=True))


urlpatterns = [
    *_ordenar('categorias'),
    *_nodos('categorias', 'categoria'),
    # R2, D-083: en Config, las ubicaciones solo se ordenan; lo demás, en el inventario.
    *_ordenar('ubicaciones'),
    _antes('ubicaciones/nueva/', 'inventario:ubicacion_nueva'),
    _antes('ubicaciones/<int:pk>/', 'inventario:ubicacion'),
    _antes('ubicaciones/<int:pk>/quitar/', 'inventario:ubicacion_quitar'),
    _antes('ubicaciones/<int:pk>/adjuntos/nuevo/', 'inventario:ubicacion_adjunto'),
    path('tiendas/', tiendas.lista, name='tiendas'),
    path('tiendas/nueva/', tiendas.editar, name='tienda_nueva'),
    path('tiendas/<int:pk>/', tiendas.editar, name='tienda'),
    path('tiendas/<int:pk>/quitar/', tiendas.quitar, name='tienda_quitar'),
    # D-069: los agentes de IA.
    path('agentes/', agentes.lista, name='agentes'),
    path('agentes/historial/', agentes.historial, name='agentes_historial'),
    path('agentes/<int:pk>/revocar/', agentes.revocar, name='agente_revocar'),
]
