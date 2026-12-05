from django.urls import path

from compras import views

app_name = 'compras'

urlpatterns = [
    path('', views.lista, name='lista'),
    path('nuevo/', views.editar, name='nuevo'),
    path('<int:pk>/', views.pedido, name='pedido'),
    path('<int:pk>/editar/', views.editar, name='editar'),
    path('<int:pk>/recibir/', views.recibir_pedido, name='recibir'),
    path('<int:pk>/adjuntos/nuevo/', views.agregar_adjunto, name='agregar_adjunto'),
]
