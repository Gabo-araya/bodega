from django.urls import path

from inventario import views

app_name = 'inventario'

urlpatterns = [
    path('', views.lista, name='lista'),
    path('<int:pk>/', views.componente, name='componente'),
]
