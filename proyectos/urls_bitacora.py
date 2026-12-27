from django.urls import path

from proyectos import views

# BIT-8: todas las bitácoras, en su propia sección del menú (/bitacora/). Cada entrada vive en
# su proyecto (/proyectos/<id>/bitacora/<entrada>/).
app_name = 'bitacora'

urlpatterns = [
    path('', views.todas_las_bitacoras, name='lista'),
    path('nueva/', views.elegir_bitacora, name='nueva'),
]
