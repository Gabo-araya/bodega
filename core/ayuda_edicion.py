"""Editar la ayuda desde Bodega (iteración 15, D-078).

Los temas de archivo no se tocan desde aquí: el usuario agrega «Mis notas» en cada uno
(NotaAyuda) y escribe temas propios (TemaPropio). Usan el editor de Markdown común (D-076) y la
página de edición de los catálogos (core/catalogo_editar.html).
"""

from django import forms
from django.contrib import messages
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.text import slugify
from django.views.decorators.http import require_http_methods

from core import ayuda
from core.editor_markdown import EditorMarkdown
from core.formularios import EstiloBootstrap
from core.models import NotaAyuda, TemaPropio

RESERVADOS = {'nuevo'}  # /ayuda/nuevo/ es crear un tema


class FormularioNotas(EstiloBootstrap, forms.ModelForm):
    class Meta:
        model = NotaAyuda
        fields = ['texto']
        widgets = {'texto': EditorMarkdown(attrs={'rows': 12}, nivel=3)}  # Bajo «Mis notas»
        help_texts = {'texto': 'En Markdown. Vacío: se quitan las notas.'}


class FormularioTemaPropio(EstiloBootstrap, forms.ModelForm):
    class Meta:
        model = TemaPropio
        fields = ['titulo', 'texto']
        widgets = {'texto': EditorMarkdown(attrs={'rows': 16}, nivel=2)}  # Bajo el <h1>


def slug_libre(titulo):
    """Un slug para un tema nuevo que no repite el de otro tema (de archivo o propio)."""
    base = slugify(titulo)[:70].strip('-') or 'tema'
    usados = {t.slug for t in ayuda.temas()} | RESERVADOS
    usados |= set(TemaPropio.objects.filter(slug__startswith=base).values_list('slug', flat=True))
    slug, n = base, 2
    while slug in usados:
        slug, n = f'{base}-{n}', n + 1
    return slug


def _migas(tema=None):
    migas = [('Ayuda', reverse('ayuda'))]
    if tema:
        migas.append((tema.titulo, tema.get_absolute_url()))
    return migas


def _pagina(request, formulario, titulo, migas, volver):
    contexto = {
        'formulario': formulario,
        'titulo': titulo,
        'seccion': 'Ayuda',
        'migas': migas,
        'volver': volver,
    }
    return render(request, 'core/catalogo_editar.html', contexto)


@require_http_methods(['GET', 'POST'])
def editar_notas(request, slug):
    tema = next((t for t in ayuda.temas() if t.slug == slug), None)
    if tema is None:  # Los temas propios se editan enteros
        raise Http404
    nota = NotaAyuda.objects.filter(tema=slug).first() or NotaAyuda(tema=slug)
    formulario = FormularioNotas(request.POST or None, instance=nota)
    if request.method == 'POST' and formulario.is_valid():
        if formulario.cleaned_data['texto'].strip():
            formulario.save()
            messages.success(request, 'Se guardaron sus notas.')
        elif nota.pk:
            nota.delete()
            messages.success(request, 'Se quitaron sus notas.')
        return redirect(f'{tema.get_absolute_url()}#mis-notas')
    titulo = f'Mis notas en «{tema.titulo}»'
    return _pagina(request, formulario, titulo, _migas(tema), tema.get_absolute_url())


@require_http_methods(['GET', 'POST'])
def editar_tema(request, slug=None):
    propio = get_object_or_404(TemaPropio, slug=slug) if slug else TemaPropio()
    formulario = FormularioTemaPropio(request.POST or None, instance=propio)
    if request.method == 'POST' and formulario.is_valid():
        if not propio.pk:
            formulario.instance.slug = slug_libre(formulario.cleaned_data['titulo'])
        guardado = formulario.save()
        messages.success(request, f'Se guardó el tema «{guardado.titulo}».')
        return redirect(guardado)
    if propio.pk:
        actual = TemaPropio.objects.get(pk=propio.pk)  # Sin lo rechazado del formulario
        titulo, volver = f'Editar «{actual.titulo}»', actual.get_absolute_url()
        migas = _migas(actual)
    else:
        titulo, volver, migas = 'Nuevo tema de la ayuda', reverse('ayuda'), _migas()
    return _pagina(request, formulario, titulo, migas, volver)


@require_http_methods(['GET', 'POST'])
def quitar_tema(request, slug):
    propio = get_object_or_404(TemaPropio, slug=slug)
    if request.method == 'POST':
        titulo = propio.titulo
        propio.delete()
        messages.success(request, f'Se quitó el tema «{titulo}».')
        return redirect('ayuda')
    contexto = {'propio': propio, 'migas': _migas(propio)}
    return render(request, 'core/ayuda_quitar.html', contexto)
