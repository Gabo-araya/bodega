from django.urls import path

from proyectos import views

app_name = 'proyectos'

urlpatterns = [
    path('', views.lista, name='lista'),
    path('nuevo/', views.editar, name='nuevo'),
    path('<int:pk>/', views.proyecto, name='proyecto'),
    path('<int:pk>/duplicar/', views.duplicar, name='duplicar'),
    path('<int:pk>/relacionados/', views.relacionados, name='relacionados'),
    path(
        '<int:pk>/relacionados/<int:relacion>/quitar/',
        views.quitar_relacionado,
        name='quitar_relacionado',
    ),
    path('<int:pk>/objetivos/', views.objetivos, name='objetivos'),
    path('<int:pk>/objetivos/editar/', views.editar_objetivos, name='editar_objetivos'),
    path('<int:pk>/materiales/', views.materiales, name='materiales'),
    path('<int:pk>/materiales/editar/', views.editar_materiales, name='editar_materiales'),
    path(
        '<int:pk>/materiales/<int:material_pk>/instalar/',
        views.instalar_material,
        name='instalar_material',
    ),
    path('<int:pk>/bitacora/', views.bitacora, name='bitacora'),
    path('<int:pk>/bitacora/nueva/', views.editar_entrada, name='nueva_entrada'),
    path('<int:pk>/bitacora/<int:entrada_pk>/', views.entrada, name='entrada'),
    path('<int:pk>/bitacora/<int:entrada_pk>/editar/', views.editar_entrada, name='editar_entrada'),
    path('<int:pk>/bitacora/<int:entrada_pk>/quitar/', views.quitar_entrada, name='quitar_entrada'),
    path(
        '<int:pk>/bitacora/<int:entrada_pk>/adjuntos/nuevo/',
        views.agregar_adjunto_entrada,
        name='agregar_adjunto_entrada',
    ),
    path('<int:pk>/galeria/', views.galeria, name='galeria'),
    path('<int:pk>/archivos/', views.archivos_proyecto, name='archivos'),
    path('<int:pk>/articulo/', views.articulo, name='articulo'),
    path('<int:pk>/articulo/exportar/', views.exportar_articulo, name='exportar_articulo'),
    path('<int:pk>/editar/', views.editar, name='editar'),
    path('<int:pk>/adjuntos/nuevo/', views.agregar_adjunto, name='agregar_adjunto'),
]
