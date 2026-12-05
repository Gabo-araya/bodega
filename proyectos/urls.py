from django.urls import path

from proyectos import views

app_name = 'proyectos'

urlpatterns = [
    path('', views.lista, name='lista'),
    path('nuevo/', views.editar, name='nuevo'),
    path('<int:pk>/', views.proyecto, name='proyecto'),
    path('<int:pk>/objetivos/', views.objetivos, name='objetivos'),
    path('<int:pk>/objetivos/editar/', views.editar_objetivos, name='editar_objetivos'),
    path('<int:pk>/materiales/', views.materiales, name='materiales'),
    path('<int:pk>/materiales/editar/', views.editar_materiales, name='editar_materiales'),
    path(
        '<int:pk>/materiales/<int:material_pk>/instalar/',
        views.instalar_material,
        name='instalar_material',
    ),
    path('<int:pk>/archivos/', views.archivos_proyecto, name='archivos'),
    path('<int:pk>/editar/', views.editar, name='editar'),
    path('<int:pk>/adjuntos/nuevo/', views.agregar_adjunto, name='agregar_adjunto'),
]
