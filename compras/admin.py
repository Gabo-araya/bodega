"""Admin de compras: las tiendas se editan aquí (COM-1). Pedidos y "por comprar" tienen sus
pantallas propias; aquí quedan para correcciones esporádicas."""

from django.contrib import admin

from compras.models import LineaPedido, Pedido, PorComprar, Tienda


@admin.register(Tienda)
class TiendaAdmin(admin.ModelAdmin):
    list_display = ['nombre', 'sitio_web']
    search_fields = ['nombre']


class LineaEnLinea(admin.TabularInline):
    model = LineaPedido
    fields = ['componente', 'cantidad', 'precio_unitario', 'variante', 'cantidad_recibida']
    readonly_fields = ['cantidad_recibida']
    autocomplete_fields = ['componente']
    extra = 0


@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    list_display = ['__str__', 'numero_orden', 'estado', 'moneda', 'total_clp']
    list_filter = ['estado', 'tienda']
    search_fields = ['numero_orden', 'vendedor', 'lineas__componente__nombre']
    list_select_related = ['tienda']
    inlines = [LineaEnLinea]
    # D-021: el estado "recibido" lo pone la recepción, que además suma al inventario.
    readonly_fields = ['estado']


@admin.register(PorComprar)
class PorComprarAdmin(admin.ModelAdmin):
    list_display = ['componente', 'cantidad', 'nota']
    autocomplete_fields = ['componente']
    list_select_related = ['componente']
