"""Etiquetas navegables (iteración 14, D-074): la lista, la página de cada una con sus
componentes y proyectos, y renombrar, fusionar y quitar.

Las etiquetas se comparten entre componentes y proyectos (D-025, confirmado en la iteración 14).
Quitar una no borra nada más: solo la saca de lo que la lleva (son muchos a muchos), y la página
de confirmación dice de cuántos. Fusionar pasa todo lo de una a otra y la quita, en una
transacción. Los cambios quedan en la auditoría (core.etiqueta está en AUDITLOG).
"""

from django import forms
from django.contrib import messages
from django.db import transaction
from django.db.models import Count
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from core import catalogos
from core.formularios import ConEtiquetas, EstiloBootstrap
from core.models import Etiqueta

ETIQUETAS = catalogos.Textos(
    'etiqueta', 'etiquetas', 'la', 'Nueva etiqueta', 'etiquetas:lista',
    migas=(('Etiquetas', 'etiquetas:lista'),),
)  # fmt: skip


def con_cuentas():
    """Las etiquetas con cuántos componentes (`n_componentes`) y proyectos (`n_proyectos`)."""
    return Etiqueta.objects.annotate(
        n_componentes=Count('componentes', distinct=True),
        n_proyectos=Count('proyectos', distinct=True),
    )


class FormularioEtiqueta(EstiloBootstrap, forms.ModelForm):
    class Meta:
        model = Etiqueta
        fields = ['nombre']
        help_texts = {'nombre': 'Cambia en todos los componentes y proyectos que la llevan.'}

    def clean_nombre(self):
        nombre = ' '.join(self.cleaned_data['nombre'].split())
        if ',' in nombre:  # En los formularios, las etiquetas se separan con comas
            raise forms.ValidationError('Sin comas: en los formularios separan las etiquetas.')
        otra = Etiqueta.objects.filter(nombre__iexact=nombre).exclude(pk=self.instance.pk).first()
        if otra:
            raise forms.ValidationError(
                f'Ya existe «{otra.nombre}». Para juntarlas, use «Fusionar con otra».'
            )
        return nombre


class FormularioFusionar(EstiloBootstrap, forms.Form):
    destino = forms.ModelChoiceField(
        label='Fusionar con',
        queryset=Etiqueta.objects.none(),
        help_text='Lo que lleva esta etiqueta pasa a llevar la elegida, y esta se quita.',
    )

    def __init__(self, *args, etiqueta, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['destino'].queryset = Etiqueta.objects.exclude(pk=etiqueta.pk)


@require_GET
def lista(request):
    contexto = {'etiquetas': con_cuentas().order_by('nombre'), 'textos': ETIQUETAS}
    return render(request, 'core/etiquetas.html', contexto)


@require_GET
def nombres(request):
    """D-075: los nombres de todas, para el selector (static/js/etiquetas.js)."""
    respuesta = JsonResponse(list(Etiqueta.objects.values_list('nombre', flat=True)), safe=False)
    respuesta['Cache-Control'] = 'no-store'  # Una recién creada debe aparecer
    return respuesta


@require_GET
def etiqueta(request, pk):
    e = get_object_or_404(con_cuentas(), pk=pk)
    contexto = {
        'etiqueta': e,
        'componentes': e.componentes.select_related('categoria').order_by('-activo', 'nombre'),
        'proyectos': e.proyectos.order_by('nombre'),
        'migas': catalogos.migas(ETIQUETAS),
    }
    return render(request, 'core/etiqueta.html', contexto)


@require_http_methods(['GET', 'POST'])
def editar(request, pk):
    e = get_object_or_404(Etiqueta, pk=pk)
    formulario = FormularioEtiqueta(request.POST or None, instance=e)
    if request.method == 'POST' and formulario.is_valid():
        formulario.save()
        messages.success(request, f'Se guardó la etiqueta «{e.nombre}».')
        return redirect(e)
    contexto = {
        'formulario': formulario,
        'titulo': f'Editar «{Etiqueta.objects.get(pk=pk).nombre}»',
        'migas': catalogos.migas(ETIQUETAS),
        'volver': e.get_absolute_url(),
        'extra_plantilla': 'core/parciales/etiqueta_otras_acciones.html',
        'etiqueta': e,
    }
    return render(request, 'core/catalogo_editar.html', contexto)


@require_http_methods(['GET', 'POST'])
def fusionar(request, pk):
    e = get_object_or_404(Etiqueta, pk=pk)
    formulario = FormularioFusionar(request.POST or None, etiqueta=e)
    if request.method == 'POST' and formulario.is_valid():
        destino = formulario.cleaned_data['destino']
        nombre = e.nombre
        with transaction.atomic():
            # Bloqueadas las dos: otra pestaña no agrega a la que se va a quitar a mitad de camino.
            list(Etiqueta.objects.select_for_update().filter(pk__in=[e.pk, destino.pk]))
            destino.componentes.add(*e.componentes.all())
            destino.proyectos.add(*e.proyectos.all())
            e.delete()
        messages.success(request, f'«{nombre}» quedó dentro de «{destino.nombre}».')
        return redirect(destino)
    contexto = {
        'formulario': formulario,
        'etiqueta': get_object_or_404(con_cuentas(), pk=pk),
        'migas': catalogos.migas(ETIQUETAS),
    }
    return render(request, 'core/etiqueta_fusionar.html', contexto)


@require_http_methods(['GET', 'POST'])
def quitar(request, pk):
    e = get_object_or_404(con_cuentas(), pk=pk)
    if request.method == 'POST':
        nombre = e.nombre
        e.delete()
        messages.success(request, f'Se quitó la etiqueta «{nombre}».')
        return redirect('etiquetas:lista')
    contexto = {'etiqueta': e, 'migas': catalogos.migas(ETIQUETAS)}
    return render(request, 'core/etiqueta_quitar.html', contexto)


# D-075: editar solo las etiquetas de un componente o un proyecto, desde su ficha.


def _modelos():
    from inventario.models import Componente
    from proyectos.models import Proyecto

    return {'componente': Componente, 'proyecto': Proyecto}


def formulario_etiquetas_de(objeto, datos=None):
    """Un formulario con solo el campo de etiquetas (ConEtiquetas) para `objeto`."""

    class FormularioEtiquetasDe(EstiloBootstrap, ConEtiquetas, forms.ModelForm):
        class Meta:
            model = type(objeto)
            fields = []

    return FormularioEtiquetasDe(datos, instance=objeto, prefix='etiquetas')


@require_POST
def editar_de(request, tipo, pk):
    modelo = _modelos().get(tipo)
    if modelo is None:
        raise Http404
    objeto = get_object_or_404(modelo, pk=pk)
    formulario = formulario_etiquetas_de(objeto, request.POST)
    if formulario.is_valid():
        formulario.save()
        messages.success(request, 'Se guardaron las etiquetas.')
    else:
        errores = ' '.join(e for lista in formulario.errors.values() for e in lista)
        messages.error(request, f'No se guardaron las etiquetas: {errores}')
    return redirect(f'{objeto.get_absolute_url()}#etiquetas')
