from django.urls import path

from archivos import views

app_name = 'archivos'

urlpatterns = [
    path('<int:pk>/', views.ver, name='ver'),
    path('<int:pk>/descargar/', views.descargar, name='descargar'),
    path('<int:pk>/leer/', views.leer, name='leer'),  # D-061
    path('<int:pk>/principal/', views.principal, name='principal'),  # D-067
    path('<int:pk>/miniatura/', views.miniatura, name='miniatura'),
    path('<int:pk>/editar/', views.editar, name='editar'),
    path('<int:pk>/quitar/', views.quitar, name='quitar'),
]
