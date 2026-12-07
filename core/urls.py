from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

from core import ayuda_edicion, editor_markdown, views
from core.formularios import FormularioEntrar
from core.menu import SECCIONES

admin.site.site_header = 'Bodega — administración'
admin.site.site_title = 'Bodega'
admin.site.index_title = 'Administración'

urlpatterns = [
    path('', views.inicio, name='inicio'),
    path(
        'entrar/',
        auth_views.LoginView.as_view(
            template_name='entrar.html',
            authentication_form=FormularioEntrar,
            redirect_authenticated_user=True,
        ),
        name='entrar',
    ),
    # LogoutView solo acepta POST: un enlace o una imagen no pueden cerrar la sesión.
    path('salir/', auth_views.LogoutView.as_view(), name='salir'),
    path('salud/', views.salud, name='salud'),
    path('buscar/', views.buscar, name='buscar'),
    # Iteración 15, D-076: la vista previa del editor de Markdown.
    path('markdown/vista-previa/', editor_markdown.vista_previa, name='vista_previa_markdown'),
    path('ayuda/', views.ayuda, name='ayuda'),  # P11, D-068
    # D-078: temas propios y «Mis notas» (antes que <slug>/, por /ayuda/nuevo/).
    path('ayuda/nuevo/', ayuda_edicion.editar_tema, name='ayuda_nuevo'),
    path('ayuda/<slug:slug>/', views.ayuda_tema, name='ayuda_tema'),
    path('ayuda/<slug:slug>/editar/', ayuda_edicion.editar_tema, name='ayuda_editar'),
    path('ayuda/<slug:slug>/quitar/', ayuda_edicion.quitar_tema, name='ayuda_quitar'),
    path('ayuda/<slug:slug>/notas/', ayuda_edicion.editar_notas, name='ayuda_notas'),
    path('mapa/', views.mapa, name='mapa'),
    path('config/', views.config, name='config'),
    path('config/', include('core.urls_config')),
    path('diagramas/marco/', views.marco_diagramas, name='marco_diagramas'),
    path('descargar-base/', views.descargar_base, name='descargar_base'),
    # Antes que admin.site.urls, para que /admin/login/ lleve al login propio.
    path('admin/login/', views.admin_entrar),
    path('admin/', admin.site.urls),
    path('api/v1/', include('agentes.urls')),  # D-069: para agentes de IA, con token
    path('etiquetas/', include('core.urls_etiquetas')),  # Iteración 14, D-074
    path('inventario/', include('inventario.urls')),
    path('archivos/', include('archivos.urls')),
    path('pedidos/', include('compras.urls')),
    path('por-comprar/lista/', include('proyectos.urls_lista_de_compras')),
    path('por-comprar/', include('compras.urls_por_comprar')),
    path('proyectos/', include('proyectos.urls')),
    path('bitacora/', include('proyectos.urls_bitacora')),
]

# Secciones del menú que todavía no existen (core/menu.py).
urlpatterns += [
    path(s.prefijo.lstrip('/'), views.provisional, {'seccion': s}, name=s.ruta)
    for s in SECCIONES
    if s.provisional
]
