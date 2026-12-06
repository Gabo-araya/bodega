"""Admin de proyectos: para correcciones esporádicas; el trabajo diario va en sus pantallas."""

from django.contrib import admin

from proyectos.models import CambioEstado, EntradaBitacora, Material, Objetivo, Proyecto, Tarea


class ObjetivoEnLinea(admin.TabularInline):
    model = Objetivo
    fields = ['texto', 'estado', 'orden']
    extra = 0


class TareaEnLinea(admin.TabularInline):
    model = Tarea
    fields = ['titulo', 'objetivo', 'estado', 'orden']
    extra = 0


class MaterialEnLinea(admin.TabularInline):
    model = Material
    fields = ['componente', 'cantidad', 'rol', 'situacion']
    autocomplete_fields = ['componente']
    # D-022: instalar descuenta del inventario con un ajuste; eso lo hace su pantalla.
    readonly_fields = ['situacion']
    extra = 0


class CambioEstadoEnLinea(admin.TabularInline):
    model = CambioEstado
    fields = ['creado', 'anterior', 'nuevo']
    readonly_fields = fields
    extra = 0
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Proyecto)
class ProyectoAdmin(admin.ModelAdmin):
    list_display = ['nombre', 'estado', 'modificado']
    list_filter = ['estado', 'etiquetas']
    search_fields = ['nombre', 'resumen']
    filter_horizontal = ['etiquetas']
    fields = [
        'nombre', 'resumen', 'descripcion', 'estado', 'repositorio', 'etiquetas',
        'url_publicacion', 'fecha_publicacion',
    ]  # fmt: skip
    inlines = [ObjetivoEnLinea, TareaEnLinea, MaterialEnLinea, CambioEstadoEnLinea]


@admin.register(EntradaBitacora)
class EntradaBitacoraAdmin(admin.ModelAdmin):
    list_display = ['fecha', 'proyecto', 'tipo', '__str__', 'publicable']
    list_filter = ['tipo', 'publicable', 'proyecto']
    list_select_related = ['proyecto']
    search_fields = ['titulo', 'texto', 'sintoma', 'causa', 'solucion']
    date_hierarchy = 'fecha'
