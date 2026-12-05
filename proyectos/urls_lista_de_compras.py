from django.urls import path

from proyectos import views

# Dentro de "Por comprar" (/por-comprar/lista/), aunque la calcula proyectos: compras no
# depende de proyectos, al revés sí.
app_name = 'lista_de_compras'

urlpatterns = [
    path('', views.lista_de_compras, name='lista'),
    path('csv/', views.lista_de_compras_csv, name='csv'),
]
