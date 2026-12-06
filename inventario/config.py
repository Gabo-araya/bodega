"""Categorías y ubicaciones en Config (D-054): el árbol, y crear, editar, mover y quitar.

Arrastrar solo ordena entre hermanas (paso 4); el padre se cambia en el formulario («Dentro
de»). Un nodo no puede quedar dentro de sí mismo ni de sus descendientes, y solo se quita si nada
lo usa (core/catalogos.py).
"""

from collections import defaultdict

from django import forms
from django.db.models import Count
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_GET, require_http_methods

from core import catalogos
from core.formularios import EstiloBootstrap, buscable
from inventario.models import Categoria, Ubicacion

CATEGORIAS = catalogos.Textos(
    'categoría', 'categorías', 'la', 'Nueva categoría', 'config:categorias'
)
UBICACIONES = catalogos.Textos(
    'ubicación', 'ubicaciones', 'la', 'Nueva ubicación', 'config:ubicaciones'
)

# Cuántos componentes tiene cada nodo, sin contar los de sus descendientes.
CONTAR = {
    Categoria: Count('componentes', distinct=True),
    Ubicacion: Count('existencias__componente', distinct=True),
}


class FormularioNodo(EstiloBootstrap, forms.ModelForm):
    """Nombre, dónde está y su orden; el padre ofrece todo el árbol menos el nodo y lo suyo."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        modelo = self._meta.model
        excluir = modelo.con_descendientes(self.instance.pk) if self.instance.pk else set()
        padre = self.fields['padre']
        padre.choices = [('', 'En el primer nivel')] + [
            (pk, ruta) for pk, ruta in modelo.en_orden_de_arbol() if pk not in excluir
        ]
        padre.label = 'Dentro de'
        padre.help_text = 'Para moverla a otro lugar, elija otro.'
        buscable(padre)


class FormularioCategoria(FormularioNodo):
    class Meta:
        model = Categoria
        fields = ['nombre', 'padre', 'orden']


class FormularioUbicacion(FormularioNodo):
    class Meta:
        model = Ubicacion
        fields = ['nombre', 'padre', 'descripcion', 'orden']


def arbol(modelo):
    """Los nodos de primer nivel, cada uno con `hijas_en_arbol` y `componentes_n`; una consulta."""
    hijas = defaultdict(list)
    for nodo in modelo.objects.annotate(componentes_n=CONTAR[modelo]):
        hijas[nodo.padre_id].append(nodo)
    for nodo_lista in hijas.values():
        for nodo in nodo_lista:
            nodo.hijas_en_arbol = hijas.get(nodo.pk, [])
    return hijas.get(None, [])


CATALOGOS = {
    'categorias': (Categoria, FormularioCategoria, CATEGORIAS),
    'ubicaciones': (Ubicacion, FormularioUbicacion, UBICACIONES),
}
# Los nombres de sus rutas (core/urls_config.py), por catálogo.
SINGULAR = {'categorias': 'categoria', 'ubicaciones': 'ubicacion'}


@require_GET
def lista(request, catalogo):
    modelo, _, textos = CATALOGOS[catalogo]
    contexto = {
        'nodos': arbol(modelo),
        'textos': textos,
        'ruta_nueva': f'config:{SINGULAR[catalogo]}_nueva',
        'ruta_editar': f'config:{SINGULAR[catalogo]}',
        'ruta_quitar': f'config:{SINGULAR[catalogo]}_quitar',
        'migas': [catalogos.migas(textos)[0]],
    }
    return render(request, 'inventario/arbol.html', contexto)


@require_http_methods(['GET', 'POST'])
def editar(request, catalogo, pk=None):
    """Crear (sin pk; `?padre=` propone dónde) o editar un nodo."""
    modelo, Formulario, textos = CATALOGOS[catalogo]
    nodo = get_object_or_404(modelo, pk=pk) if pk else modelo()
    inicial = {}
    if not pk and (padre := request.GET.get('padre', '')).isdigit():
        inicial['padre'] = int(padre)
    formulario = Formulario(request.POST or None, instance=nodo, initial=inicial)
    return catalogos.editar(request, nodo, formulario, textos)


@require_http_methods(['GET', 'POST'])
def quitar(request, catalogo, pk):
    modelo, _, textos = CATALOGOS[catalogo]
    return catalogos.quitar(request, get_object_or_404(modelo, pk=pk), textos)
