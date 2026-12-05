"""Pantallas de proyectos (PRY-1, PRY-2, PRY-7). La ficha va en pestañas, cada una su página."""

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_http_methods

from archivos import views as archivos
from core import filas
from core.htmx import render_htmx
from core.listas import paginar, valores_de_filtros
from proyectos.filtros import FiltrosProyectos, filtrar_proyectos
from proyectos.formularios import OBJETIVOS, TAREAS, FormularioProyecto, FormularioSoloProyecto
from proyectos.models import EstadoObjetivo, EstadoTarea, Proyecto

# PRY-7: (nombre, ruta). Las demás pestañas se suman a medida que existen.
PESTANAS = [
    ('Resumen', 'proyectos:proyecto'),
    ('Objetivos y tareas', 'proyectos:objetivos'),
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
        # «is None»: un QuerySet en un «or» se evalúa entero para saber si está vacío.
        (Proyecto.objects if consulta is None else consulta)
        .select_related('portada')
        .prefetch_related('etiquetas'),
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
def objetivos(request, pk):
    """Pestaña Objetivos y tareas: cada objetivo con sus tareas; al final, las sueltas."""
    return _ficha(
        request,
        pk,
        'Objetivos y tareas',
        'proyectos/objetivos.html',
        Proyecto.objects.prefetch_related('objetivos', 'tareas'),
        plan=_plan,
    )


def _plan(proyecto):
    """Objetivos con sus tareas, tareas sin objetivo y el avance (lo descartado no cuenta)."""
    objetivos, tareas = list(proyecto.objetivos.all()), list(proyecto.tareas.all())
    por_objetivo = {o.pk: [] for o in objetivos}
    sueltas = []
    for t in tareas:
        por_objetivo.get(t.objetivo_id, sueltas).append(t)
    vigentes_o = [o for o in objetivos if o.estado != EstadoObjetivo.DESCARTADO]
    vigentes_t = [t for t in tareas if t.estado != EstadoTarea.DESCARTADA]
    return {
        'objetivos': [(o, por_objetivo[o.pk]) for o in objetivos],
        'sueltas': sueltas,
        'cumplidos': sum(o.estado == EstadoObjetivo.CUMPLIDO for o in vigentes_o),
        'objetivos_vigentes': len(vigentes_o),
        'hechas': sum(t.estado == EstadoTarea.HECHA for t in vigentes_t),
        'tareas_vigentes': len(vigentes_t),
    }


@require_http_methods(['GET', 'POST'])
def editar_objetivos(request, pk):
    """Objetivos y tareas en un solo formulario con filas; todo o nada (core/filas.py)."""
    proyecto = get_object_or_404(Proyecto, pk=pk)
    datos = request.POST if request.method == 'POST' else None
    formulario = FormularioSoloProyecto(datos, instance=proyecto)
    secciones = filas.formsets_de([OBJETIVOS, TAREAS], proyecto, datos)
    # Se guardan primero las tareas: si en el mismo envío se quita un objetivo, sus tareas ya
    # están guardadas y el borrado las deja sin objetivo (SET_NULL), en vez de apuntar a nada.
    if datos is not None and filas.guardar(formulario, secciones[::-1]):
        messages.success(request, 'Se guardaron los objetivos y las tareas.')
        if filas.seguir_editando(request):
            return redirect('proyectos:editar_objetivos', pk=pk)
        return redirect('proyectos:objetivos', pk=pk)

    volver = reverse('proyectos:objetivos', args=[pk])
    contexto = {
        **filas.contexto(formulario, secciones, enviado=datos is not None),
        'proyecto': proyecto,
        'migas': [*proyecto.migas(), ('Objetivos y tareas', volver)],
        'volver': volver,
    }
    return render(request, 'proyectos/editar_objetivos.html', contexto)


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
