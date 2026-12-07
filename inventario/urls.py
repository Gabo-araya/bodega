from django.urls import path

from inventario import config as arboles
from inventario import views

UBICACIONES = {'catalogo': 'ubicaciones'}

app_name = 'inventario'

urlpatterns = [
    path('', views.lista, name='lista'),
    path('csv/', views.lista_csv, name='csv'),
    path('ubicaciones/', views.ubicaciones, name='ubicaciones'),  # D-063
    # R2, D-083: crear, editar, quitar y fotos de una ubicación (antes en Config).
    path('ubicaciones/nueva/', arboles.editar, UBICACIONES, name='ubicacion_nueva'),
    path('ubicaciones/<int:pk>/', arboles.editar, UBICACIONES, name='ubicacion'),
    path('ubicaciones/<int:pk>/quitar/', arboles.quitar, UBICACIONES, name='ubicacion_quitar'),
    # D-060: fotos y documentos de una ubicación.
    path(
        'ubicaciones/<int:pk>/adjuntos/nuevo/',
        arboles.agregar_adjunto,
        name='ubicacion_adjunto',
    ),
    path('nuevo/', views.editar_componente, name='nuevo'),
    path('<int:pk>/', views.componente, name='componente'),
    path('<int:pk>/editar/', views.editar_componente, name='editar'),
    path('<int:pk>/adjuntos/nuevo/', views.agregar_adjunto, name='agregar_adjunto'),
    path('<int:pk>/documentos/', views.documentos, name='documentos'),
    path(
        '<int:pk>/documentos/<int:adjunto>/soltar/',
        views.soltar_documento,
        name='soltar_documento',
    ),
    path('<int:pk>/existencias/<int:existencia>/ajustar/', views.ajustar, name='ajustar'),
    path('<int:pk>/equivalentes/', views.equivalentes, name='equivalentes'),
    path(
        '<int:pk>/equivalentes/<int:equivalencia>/quitar/',
        views.quitar_equivalente,
        name='quitar_equivalente',
    ),
]
