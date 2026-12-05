from django.contrib import messages
from django.db import transaction
from django.db.models import Prefetch
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_http_methods

from archivos import views as archivos
from core.htmx import render_htmx
from core.listas import paginar, valores_de_filtros
from inventario.filtros import FiltrosInventario, filtrar_componentes
from inventario.formularios import FormularioComponente, formsets_de
from inventario.models import Componente, Existencia, Ubicacion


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
            'especificaciones',
            'enlaces',
            'adjuntos',
            Prefetch('existencias', queryset=existencias),
        ),
        pk=pk,
    )
    contexto = {
        'componente': componente,
        **archivos.contexto_adjuntos(
            componente.adjuntos.all(), reverse('inventario:agregar_adjunto', args=[pk])
        ),
    }
    return render(request, 'inventario/componente.html', contexto)


@require_http_methods(['GET', 'POST'])
def agregar_adjunto(request, pk):
    return archivos.subir(request, componente=get_object_or_404(Componente, pk=pk))


BOTON_SEGUIR = 'seguir'  # name del botón "Guardar y seguir editando"


@require_http_methods(['GET', 'POST'])
def editar_componente(request, pk=None):
    """D-016: crear (sin pk) o editar un componente con sus filas, todo en una página.

    Todo o nada: si el componente o alguna fila tiene un error, no se guarda nada.
    """
    componente = get_object_or_404(Componente, pk=pk) if pk else Componente()
    datos = request.POST if request.method == 'POST' else None
    formulario = FormularioComponente(datos, instance=componente)
    secciones = formsets_de(componente, datos)

    if datos is not None:
        # Validar todo (no all() con cortocircuito): así se ven todos los errores a la vez.
        validos = [formulario.is_valid()] + [fs.is_valid() for _, fs in secciones]
        if all(validos):
            with transaction.atomic():
                componente = formulario.save()
                for _, formset in secciones:
                    formset.instance = componente
                    formset.save()
            messages.success(request, f'Se guardó «{componente.nombre}».')
            if BOTON_SEGUIR in request.POST:
                return redirect('inventario:editar', pk=componente.pk)
            return redirect(componente)

    con_errores = [s for s, fs in secciones if datos is not None and not fs.is_valid()]
    contexto = {
        'componente': componente,
        'formulario': formulario,
        'secciones': secciones,
        'secciones_con_errores': [(s.prefijo, s.titulo) for s in con_errores],
        'boton_seguir': BOTON_SEGUIR,
        'volver': componente.get_absolute_url() if componente.pk else reverse('inventario:lista'),
        'hay_ubicaciones': Ubicacion.objects.exists(),
        'migas_nuevo': [('Inventario', reverse('inventario:lista'))],
    }
    return render(request, 'inventario/editar.html', contexto)
