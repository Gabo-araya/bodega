"""Etiquetas (iteración 14, D-074): core/etiquetas.py."""

from django.urls import path

from core import etiquetas

app_name = 'etiquetas'

urlpatterns = [
    path('', etiquetas.lista, name='lista'),
    path('<int:pk>/', etiquetas.etiqueta, name='etiqueta'),
    path('<int:pk>/editar/', etiquetas.editar, name='editar'),
    path('<int:pk>/fusionar/', etiquetas.fusionar, name='fusionar'),
    path('<int:pk>/quitar/', etiquetas.quitar, name='quitar'),
]
