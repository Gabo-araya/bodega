"""Config › Agentes (D-069): crear y revocar tokens y ver el historial. Solo para staff: un
token da acceso a todo Bodega por la API."""

from functools import wraps

from django import forms
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods

from agentes.models import AccionAgente, TokenAgente
from core.formularios import EstiloBootstrap
from core.htmx import render_htmx
from core.listas import paginar, valores_de_filtros

MIGAS = [('Config', 'config'), ('Agentes', 'config:agentes')]


def solo_staff(vista):
    @wraps(vista)
    def envuelta(request, *args, **kwargs):
        if not request.user.is_staff:
            raise PermissionDenied
        return vista(request, *args, **kwargs)

    return envuelta


def _migas(hasta=2):
    return [(texto, reverse(ruta)) for texto, ruta in MIGAS[:hasta]]


class FormularioToken(EstiloBootstrap, forms.ModelForm):
    class Meta:
        model = TokenAgente
        fields = ['nombre', 'permiso']
        widgets = {'permiso': forms.RadioSelect}


class FiltrosHistorial(EstiloBootstrap, forms.Form):
    marcar_errores = False
    token = forms.TypedChoiceField(label='Token', required=False, coerce=int)
    resultado = forms.ChoiceField(
        label='Resultado',
        required=False,
        choices=[('', 'Todos'), ('ok', 'Exitosas'), ('error', 'Rechazadas o con error')],
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['token'].choices = [('', 'Todos')] + [
            (t.pk, str(t)) for t in TokenAgente.objects.all()
        ]


@require_http_methods(['GET', 'POST'])
@never_cache  # La respuesta al crear trae el secreto: que no quede en el caché
@solo_staff
def lista(request):
    """Los tokens y uno nuevo. Al crearlo, el secreto se muestra en esta misma respuesta (sin
    redirigir): no se guarda en ninguna parte para mostrarlo después."""
    formulario = FormularioToken(request.POST or None)
    secreto = token_nuevo = None
    if request.method == 'POST' and formulario.is_valid():
        token_nuevo, secreto = TokenAgente.crear(
            formulario.cleaned_data['nombre'], formulario.cleaned_data['permiso'], request.user
        )
        formulario = FormularioToken()
    contexto = {
        'tokens': TokenAgente.objects.all(),
        'formulario': formulario,
        'secreto': secreto,
        'token_nuevo': token_nuevo,
        'migas': _migas(1),
        'url_mcp': request.build_absolute_uri('/'),
    }
    return render(request, 'agentes/lista.html', contexto)


@require_http_methods(['GET', 'POST'])
@solo_staff
def revocar(request, pk):
    token = get_object_or_404(TokenAgente, pk=pk, revocado__isnull=True)
    if request.method == 'POST':
        token.revocar()
        messages.success(request, f'Se revocó «{token.nombre}»: ya no sirve para entrar.')
        return redirect('config:agentes')
    return render(request, 'agentes/revocar.html', {'token': token, 'migas': _migas()})


@require_GET
@solo_staff
def historial(request):
    filtros = FiltrosHistorial(request.GET)
    valores = valores_de_filtros(filtros)
    acciones = AccionAgente.objects.select_related('token')
    if valores['token']:
        acciones = acciones.filter(token_id=valores['token'])
    if valores['resultado'] == 'ok':
        acciones = acciones.filter(estado__lt=400)
    elif valores['resultado'] == 'error':
        acciones = acciones.filter(estado__gte=400)
    contexto = {
        'filtros': filtros,
        'pagina': paginar(request, acciones),
        'sustantivo': 'acción',
        'plural': 'acciones',
        'migas': _migas(),
        'plantilla_resultados': 'agentes/parciales/historial_resultados.html',
    }
    plantilla = 'agentes/historial.html'
    return render_htmx(request, plantilla, 'parciales/lista_htmx.html', contexto)
