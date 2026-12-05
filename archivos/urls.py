from django.urls import path

from archivos import views

app_name = 'archivos'

urlpatterns = [
    path('<int:pk>/', views.ver, name='ver'),
    path('<int:pk>/descargar/', views.descargar, name='descargar'),
    path('<int:pk>/miniatura/', views.miniatura, name='miniatura'),
]
