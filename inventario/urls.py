from django.urls import path

from inventario import views

app_name = 'inventario'

urlpatterns = [
    path('', views.lista, name='lista'),
    path('csv/', views.lista_csv, name='csv'),
    path('nuevo/', views.editar_componente, name='nuevo'),
    path('<int:pk>/', views.componente, name='componente'),
    path('<int:pk>/editar/', views.editar_componente, name='editar'),
    path('<int:pk>/adjuntos/nuevo/', views.agregar_adjunto, name='agregar_adjunto'),
    path('<int:pk>/existencias/<int:existencia>/ajustar/', views.ajustar, name='ajustar'),
]
