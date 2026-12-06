"""Config (D-052, D-054): la página y los catálogos que se editan ahí."""

from django.urls import path

from agentes import config as agentes
from compras import config as tiendas
from inventario import config as arboles

app_name = 'config'


def _arbol(catalogo, singular):
    """Las cinco rutas de un árbol; sus nombres los usa inventario.config.SINGULAR."""
    return [
        path(f'{catalogo}/', arboles.lista, {'catalogo': catalogo}, name=catalogo),
        path(
            f'{catalogo}/ordenar/',
            arboles.ordenar,
            {'catalogo': catalogo},
            name=f'{catalogo}_ordenar',
        ),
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


urlpatterns = [
    *_arbol('categorias', 'categoria'),
    *_arbol('ubicaciones', 'ubicacion'),
    # D-060: fotos y documentos de una ubicación.
    path('ubicaciones/<int:pk>/adjuntos/nuevo/', arboles.agregar_adjunto, name='ubicacion_adjunto'),
    path('tiendas/', tiendas.lista, name='tiendas'),
    path('tiendas/nueva/', tiendas.editar, name='tienda_nueva'),
    path('tiendas/<int:pk>/', tiendas.editar, name='tienda'),
    path('tiendas/<int:pk>/quitar/', tiendas.quitar, name='tienda_quitar'),
    # D-069: los agentes de IA.
    path('agentes/', agentes.lista, name='agentes'),
    path('agentes/historial/', agentes.historial, name='agentes_historial'),
    path('agentes/<int:pk>/revocar/', agentes.revocar, name='agente_revocar'),
]
