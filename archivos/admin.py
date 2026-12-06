"""Los adjuntos se suben desde la ficha del componente, que revisa cada archivo (servicios.py).
Aquí solo se ven y se corrigen sus datos: el admin no puede subir archivos."""

from django.contrib import admin
from django.utils.html import format_html

from archivos.models import Adjunto
from archivos.views import CON_DUENO


@admin.register(Adjunto)
class AdjuntoAdmin(admin.ModelAdmin):
    list_display = ['titulo', 'tipo', 'de', 'forma', 'tamano', 'publicable']
    list_filter = ['tipo', 'forma', 'publicable']
    search_fields = ['titulo', 'componente__nombre', 'pedido__numero_orden']
    fields = [
        'titulo',
        'tipo',
        'texto_alternativo',
        'publicable',
        'componente',
        'pedido',
        'proyecto',
        'entrada',
        'ubicacion',
        'ver_archivo',
    ]
    readonly_fields = ['componente', 'pedido', 'proyecto', 'entrada', 'ubicacion', 'ver_archivo']
    list_select_related = CON_DUENO

    @admin.display(description='de')
    def de(self, obj):
        return obj.dueno

    def has_add_permission(self, request):
        return False

    @admin.display(description='archivo')
    def ver_archivo(self, obj):
        # Por la vista con sesión: los archivos no tienen URL pública (DOC-5).
        return format_html('<a href="{}">{}</a>', obj.get_absolute_url(), obj.nombre_descarga)
