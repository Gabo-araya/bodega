from django.db.models import Prefetch
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_GET

from core.htmx import render_htmx
from core.listas import paginar, valores_de_filtros
from inventario.filtros import FiltrosInventario, filtrar_componentes
from inventario.models import Componente, Existencia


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


@require_GET
def componente(request, pk):
    """Ficha del componente: qué es, cómo es, cuántos hay y dónde. También los desactivados."""
    existencias = Existencia.objects.select_related('ubicacion__padre__padre')
    componente = get_object_or_404(
        Componente.objects.con_cantidades()
        .select_related('categoria__padre__padre')
        .prefetch_related(
            'especificaciones', 'enlaces', Prefetch('existencias', queryset=existencias)
        ),
        pk=pk,
    )
    return render(request, 'inventario/componente.html', {'componente': componente})
