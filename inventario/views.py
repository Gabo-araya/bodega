from django.views.decorators.http import require_GET

from core.htmx import render_htmx
from core.listas import paginar, valores_de_filtros
from inventario.filtros import FiltrosInventario, filtrar_componentes
from inventario.models import Componente


@require_GET
def lista(request):
    """INV-6: qué hay y dónde está. Con HTMX, solo el fragmento de resultados."""
    filtros = FiltrosInventario(request.GET)
    pagina = paginar(request, filtrar_componentes(valores_de_filtros(filtros)))
    contexto = {
        'filtros': filtros,
        'pagina': pagina,
        'inventario_vacio': not Componente.objects.activos().exists(),
    }
    return render_htmx(
        request, 'inventario/lista.html', 'inventario/parciales/lista.html', contexto
    )
