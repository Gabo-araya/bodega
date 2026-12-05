"""Rutas de "por comprar" (D-019): en /por-comprar/ y no bajo /pedidos/, para que el menú
marque solo esta sección."""

from django.urls import path

from compras import views

app_name = 'por_comprar'

urlpatterns = [
    path('', views.por_comprar, name='lista'),
    path('anotar/<int:componente_pk>/', views.anotar_por_comprar, name='anotar'),
    path('<int:pk>/quitar/', views.quitar_por_comprar, name='quitar'),
]
