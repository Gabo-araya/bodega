from django.contrib import admin

from agentes.models import AccionAgente, TokenAgente


@admin.register(TokenAgente)
class TokenAgenteAdmin(admin.ModelAdmin):
    """Solo para mirar: se crean y revocan en Config › Agentes (el secreto se ve una vez)."""

    list_display = ['nombre', 'prefijo', 'permiso', 'creado', 'ultimo_uso', 'revocado']
    readonly_fields = ['nombre', 'permiso', 'prefijo', 'creado_por', 'ultimo_uso', 'revocado']
    exclude = ['huella']

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(AccionAgente)
class AccionAgenteAdmin(admin.ModelAdmin):
    """El historial no se cambia ni se borra."""

    list_display = ['cuando', 'token', 'herramienta', 'estado', 'ip', 'duracion_ms']
    list_filter = ['token', 'herramienta', 'estado']

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
