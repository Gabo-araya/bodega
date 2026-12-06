"""Tiendas en Config (D-054): la lista, y crear, editar y quitar (solo si no tiene pedidos)."""

from django import forms
from django.db.models import Count
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_GET, require_http_methods

from compras.models import Tienda
from core import catalogos
from core.formularios import EstiloBootstrap

TIENDAS = catalogos.Textos('tienda', 'tiendas', 'la', 'Nueva tienda', 'config:tiendas')


class FormularioTienda(EstiloBootstrap, forms.ModelForm):
    class Meta:
        model = Tienda
        fields = ['nombre', 'sitio_web']


@require_GET
def lista(request):
    contexto = {
        'tiendas': Tienda.objects.annotate(pedidos_n=Count('pedidos')).order_by('nombre'),
        'textos': TIENDAS,
        'migas': [catalogos.migas(TIENDAS)[0]],
    }
    return render(request, 'compras/tiendas.html', contexto)


@require_http_methods(['GET', 'POST'])
def editar(request, pk=None):
    tienda = get_object_or_404(Tienda, pk=pk) if pk else Tienda()
    formulario = FormularioTienda(request.POST or None, instance=tienda)
    return catalogos.editar(request, tienda, formulario, TIENDAS)


@require_http_methods(['GET', 'POST'])
def quitar(request, pk):
    return catalogos.quitar(request, get_object_or_404(Tienda, pk=pk), TIENDAS)
