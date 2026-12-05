"""Pantallas de proyectos (PRY-1, PRY-2, PRY-7). La ficha va en pestañas, cada una su página."""

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_http_methods

from archivos import views as archivos
from core.htmx import render_htmx
from core.listas import paginar, valores_de_filtros
from proyectos.filtros import FiltrosProyectos, filtrar_proyectos
from proyectos.formularios import FormularioProyecto
from proyectos.models import Proyecto

# PRY-7: (nombre, ruta). Las demás pestañas se suman a medida que existen.
PESTANAS = [
    ('Resumen', 'proyectos:proyecto'),
    ('Archivos', 'proyectos:archivos'),
]


@require_GET
def lista(request):
    filtros = FiltrosProyectos(request.GET)
    contexto = {
        'filtros': filtros,
        'pagina': paginar(request, filtrar_proyectos(valores_de_filtros(filtros))),
        'sin_proyectos': not Proyecto.objects.exists(),
        'sustantivo': 'proyecto',
        'plantilla_resultados': 'proyectos/parciales/resultados.html',
    }
    return render_htmx(request, 'proyectos/lista.html', 'parciales/lista_htmx.html', contexto)


def _ficha(request, pk, pestana, plantilla, consulta=None, **contexto):
    """Página de una pestaña: el proyecto, sus pestañas con la actual marcada y lo propio."""
    proyecto = get_object_or_404(
        (consulta or Proyecto.objects).select_related('portada').prefetch_related('etiquetas'),
        pk=pk,
    )
    contexto = {
        'proyecto': proyecto,
        'pestanas': [(n, reverse(r, args=[pk]), n == pestana) for n, r in PESTANAS],
        'pestana': pestana,
        **{k: v(proyecto) if callable(v) else v for k, v in contexto.items()},
    }
    return render(request, plantilla, contexto)


@require_GET
def proyecto(request, pk):
    """Pestaña Resumen: portada, descripción, repositorio e historial de estados."""
    return _ficha(
        request,
        pk,
        'Resumen',
        'proyectos/proyecto.html',
        Proyecto.objects.prefetch_related('cambios_de_estado'),
    )


@require_GET
def archivos_proyecto(request, pk):
    """Pestaña Archivos: fotos, diagramas, código y manuales del proyecto."""
    return _ficha(
        request,
        pk,
        'Archivos',
        'proyectos/archivos.html',
        Proyecto.objects.prefetch_related('adjuntos'),
        adjuntos=lambda p: archivos.contexto_adjuntos(
            p.adjuntos.all(), reverse('proyectos:agregar_adjunto', args=[p.pk])
        ),
    )


@require_http_methods(['GET', 'POST'])
def agregar_adjunto(request, pk):
    return archivos.subir(request, proyecto=get_object_or_404(Proyecto, pk=pk))


@require_http_methods(['GET', 'POST'])
def editar(request, pk=None):
    """Crear (sin pk) o editar los datos de un proyecto."""
    proyecto = (
        get_object_or_404(Proyecto.objects.prefetch_related('etiquetas'), pk=pk)
        if pk
        else Proyecto()
    )
    datos = request.POST if request.method == 'POST' else None
    formulario = FormularioProyecto(datos, instance=proyecto)
    if datos is not None and formulario.is_valid():
        guardado = formulario.save()
        messages.success(request, f'Se guardó el proyecto «{guardado}».')
        return redirect(guardado)

    contexto = {
        'formulario': formulario,
        'proyecto': proyecto,
        'migas': proyecto.migas() if proyecto.pk else [('Proyectos', reverse('proyectos:lista'))],
        'actual': 'Editar' if proyecto.pk else 'Nuevo proyecto',
        'volver': proyecto.get_absolute_url() if proyecto.pk else reverse('proyectos:lista'),
    }
    return render(request, 'proyectos/editar.html', contexto)
