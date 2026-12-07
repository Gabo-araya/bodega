"""Etiquetas (iteración 14, D-074): core/etiquetas.py."""

from django.urls import path

from core import etiquetas

app_name = 'etiquetas'

urlpatterns = [
    path('', etiquetas.lista, name='lista'),
    path('nombres.json', etiquetas.nombres, name='nombres'),  # D-075
    path('<int:pk>/', etiquetas.etiqueta, name='etiqueta'),
    path('<int:pk>/editar/', etiquetas.editar, name='editar'),
    path('<int:pk>/fusionar/', etiquetas.fusionar, name='fusionar'),
    path('<int:pk>/quitar/', etiquetas.quitar, name='quitar'),
    # D-075: desde la ficha de un componente o un proyecto.
    path('de/<str:tipo>/<int:pk>/', etiquetas.editar_de, name='editar_de'),
]
