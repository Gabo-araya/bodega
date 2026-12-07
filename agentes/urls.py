"""/api/v1/ (D-069): la API para agentes de IA. Ver agentes/api.py."""

from django.urls import path

from agentes import escritura, lectura

app_name = 'api'

urlpatterns = [
    path('', lectura.indice, name='indice'),
    path('buscar/', lectura.buscar, name='buscar'),
    path('componentes/', lectura.componentes, name='componentes'),
    path('componentes/<int:pk>/', lectura.componente, name='componente'),
    path('ubicaciones/', lectura.ubicaciones, name='ubicaciones'),
    path('ubicaciones/<int:pk>/', lectura.ubicacion, name='ubicacion'),
    path('por-comprar/', lectura.por_comprar, name='por_comprar'),
    path('pedidos/', lectura.pedidos, name='pedidos'),
    path('etiquetas/', lectura.etiquetas, name='etiquetas'),  # Iteración 14
    path('proyectos/', lectura.proyectos, name='proyectos'),
    path('proyectos/<int:pk>/', lectura.proyecto, name='proyecto'),
    path('proyectos/<int:pk>/bitacora/', lectura.bitacora, name='bitacora'),
    path('ayuda/', lectura.ayuda_temas, name='ayuda'),
    path('ayuda/<slug:slug>/', lectura.ayuda_tema, name='ayuda_tema'),
    # Paso 4: escritura, sin eliminar (solo con un token de escritura).
    path('por-comprar/anotar/', escritura.anotar_por_comprar, name='anotar_por_comprar'),
    path('proyectos/<int:pk>/bitacora/nueva/', escritura.nueva_entrada, name='nueva_entrada'),
    path('existencias/<int:pk>/ajustar/', escritura.ajustar, name='ajustar'),
]
