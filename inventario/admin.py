"""Admin del inventario: categorías y ubicaciones. Los componentes se cargan en el formulario
propio (D-016); aquí siguen disponibles para correcciones esporádicas."""

from django.contrib import admin

from inventario.models import (
    AjusteInventario,
    Categoria,
    Componente,
    Enlace,
    Especificacion,
    Existencia,
    Ubicacion,
)


class JerarquiaAdmin(admin.ModelAdmin):
    list_display = ['ruta', 'orden']
    list_select_related = ['padre__padre__padre']
    search_fields = ['nombre']
    autocomplete_fields = ['padre']

    @admin.display(description='ruta', ordering='nombre')
    def ruta(self, obj):
        return obj.ruta


@admin.register(Categoria)
class CategoriaAdmin(JerarquiaAdmin):
    fields = ['nombre', 'padre', 'orden']


@admin.register(Ubicacion)
class UbicacionAdmin(JerarquiaAdmin):
    list_display = ['ruta', 'descripcion', 'orden']
    fields = ['nombre', 'padre', 'descripcion', 'orden']


class EspecificacionEnLinea(admin.TabularInline):
    model = Especificacion
    fields = ['nombre', 'valor', 'unidad', 'orden']
    extra = 1


class EnlaceEnLinea(admin.TabularInline):
    model = Enlace
    fields = ['titulo', 'url']
    extra = 1


class ExistenciaEnLinea(admin.TabularInline):
    model = Existencia
    fields = ['ubicacion', 'estado', 'cantidad', 'nota']
    autocomplete_fields = ['ubicacion']
    extra = 1


@admin.register(Componente)
class ComponenteAdmin(admin.ModelAdmin):
    list_display = ['nombre', 'modelo', 'categoria', 'disponible', 'activo']
    list_filter = ['activo', 'categoria']
    search_fields = ['nombre', 'modelo', 'fabricante', 'resumen']
    autocomplete_fields = ['categoria']
    fieldsets = [
        (None, {'fields': ['nombre', 'categoria', 'fabricante', 'modelo', 'resumen', 'activo']}),
        ('Descripción', {'fields': ['explicacion', 'notas']}),
    ]
    inlines = [EspecificacionEnLinea, ExistenciaEnLinea, EnlaceEnLinea]

    def get_queryset(self, request):
        return super().get_queryset(request).con_cantidades().select_related('categoria__padre')

    @admin.display(description='disponible', ordering='disponible')
    def disponible(self, obj):
        return obj.disponible


@admin.register(Existencia)
class ExistenciaAdmin(admin.ModelAdmin):
    """Vista de todas las existencias, para buscar qué hay en una caja."""

    list_display = ['componente', 'ubicacion', 'estado', 'cantidad']
    list_filter = ['estado', 'ubicacion']
    search_fields = ['componente__nombre', 'componente__modelo', 'ubicacion__nombre']
    autocomplete_fields = ['componente', 'ubicacion']
    list_select_related = ['componente', 'ubicacion__padre__padre']


@admin.register(AjusteInventario)
class AjusteInventarioAdmin(admin.ModelAdmin):
    """Solo lectura: los ajustes son el rastro de lo que salió o entró (INV-5, D-022)."""

    list_display = ['creado', 'componente', 'ubicacion', 'diferencia', 'motivo', 'nota']
    list_filter = ['motivo']
    list_select_related = ['componente', 'ubicacion__padre__padre']
    search_fields = ['componente__nombre', 'nota']

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
