"""Categorías y ubicaciones en Config (D-054): el árbol, y crear, editar, mover y quitar.

Arrastrar solo ordena entre hermanas (D-055); el padre se cambia en el formulario («Dentro
de»). Un nodo no puede quedar dentro de sí mismo ni de sus descendientes, y solo se quita si nada
lo usa (core/catalogos.py).

Crear al vuelo (D-056): el formulario del componente ofrece «Nueva categoría» y «Nueva
ubicación» junto a esos campos (`crear_al_vuelo`). Con HTMX, la misma ruta de «nueva» entrega el
formulario para una ventana (<dialog>); al guardar responde 204 con el evento `bodega:creado`,
que trae las opciones nuevas, y static/js/crear_al_vuelo.js recarga las listas.
"""

import json
from collections import defaultdict

from django import forms
from django.contrib import messages
from django.db import transaction
from django.db.models import Count
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.cache import patch_vary_headers
from django.utils.html import format_html
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from archivos import views as archivos
from core import catalogos
from core.filas import ConOrden
from core.formularios import EstiloBootstrap, buscable
from core.htmx import es_parcial
from inventario.models import Categoria, Ubicacion

CATEGORIAS = catalogos.Textos(
    'categoría', 'categorías', 'la', 'Nueva categoría', 'config:categorias'
)
UBICACIONES = catalogos.Textos(
    'ubicación',
    'ubicaciones',
    'la',
    'Nueva ubicación',
    'config:ubicaciones',
    # Pedido del usuario (paso 9): las migas llevan a la pestaña Ubicaciones del inventario.
    migas=(('Inventario', 'inventario:lista'), ('Ubicaciones', 'inventario:ubicaciones')),
)

# Cuántos componentes tiene cada nodo, sin contar los de sus descendientes.
CONTAR = {
    Categoria: Count('componentes', distinct=True),
    Ubicacion: Count('existencias__componente', distinct=True),
}


class FormularioNodo(ConOrden, EstiloBootstrap, forms.ModelForm):
    """Nombre, dónde está y su orden; el padre ofrece todo el árbol menos el nodo y lo suyo.
    Sin orden, una nueva va al final de sus hermanas (ConOrden)."""

    padre = 'padre'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        modelo = self._meta.model
        excluir = modelo.con_descendientes(self.instance.pk) if self.instance.pk else set()
        padre = self.fields['padre']
        padre.choices = [('', 'En el primer nivel')] + [
            (pk, ruta) for pk, ruta in modelo.en_orden_de_arbol() if pk not in excluir
        ]
        padre.label = 'Dentro de'
        padre.help_text = (
            'Para moverla a otro lugar, elija otro.'
            if self.instance.pk
            else 'Dónde va; si no elige ninguna, queda en el primer nivel.'
        )
        buscable(padre)
        self.fields['orden'].help_text = 'Las de menor número van primero; sin número, al final.'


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
    # order_by explícito: Django no aplica Meta.ordering a las consultas con agregados.
    nodos = modelo.objects.annotate(componentes_n=CONTAR[modelo]).order_by(*modelo._meta.ordering)
    for nodo in nodos:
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
        'ruta_ordenar': f'config:{catalogo}_ordenar',
        'migas': [('Config', reverse('config'))],
    }
    return render(request, 'inventario/arbol.html', contexto)


def crear_al_vuelo(campo, catalogo):
    """D-056: junto al campo, un enlace para crear una nueva sin salir del formulario
    (templates/parciales/campo.html). `data-catalogo`: qué listas recargar al crearla."""
    _, _, textos = CATALOGOS[catalogo]
    campo.widget.attrs['data-catalogo'] = catalogo
    campo.crear_al_vuelo = (textos.nueva, reverse(f'config:{SINGULAR[catalogo]}_nueva'))


@require_http_methods(['GET', 'POST'])
def editar(request, catalogo, pk=None):
    """Crear (sin pk; `?padre=` propone dónde) o editar un nodo. Crear, también en una ventana."""
    modelo, Formulario, textos = CATALOGOS[catalogo]
    nodo = get_object_or_404(modelo, pk=pk) if pk else modelo()
    inicial = {}
    if not pk and (padre := request.GET.get('padre', '')).isdigit():
        inicial['padre'] = int(padre)
    al_vuelo = pk is None and es_parcial(request)
    # En la ventana, con prefijo: sus ids no chocan con los del formulario del componente.
    prefijo = 'nueva' if al_vuelo else None
    formulario = Formulario(request.POST or None, instance=nodo, initial=inicial, prefix=prefijo)
    if al_vuelo:
        respuesta = _al_vuelo(request, modelo, formulario, textos, catalogo)
    else:
        extra = None
        if pk and modelo is Ubicacion:  # D-060: sus fotos y documentos, bajo el formulario
            extra = {
                **archivos.contexto_adjuntos(
                    nodo.adjuntos.all(), reverse('config:ubicacion_adjunto', args=[pk])
                ),
                'estrella': {'principal': nodo.foto_id},  # D-067
            }
        respuesta = catalogos.editar(request, nodo, formulario, textos, extra)
    # La misma dirección entrega la página o la ventana: que el caché no las mezcle.
    patch_vary_headers(respuesta, ['HX-Request'])
    return respuesta


def _al_vuelo(request, modelo, formulario, textos, catalogo):
    """La ventana de crear al vuelo (D-056): el formulario sin el orden (va al final)."""
    del formulario.fields['orden']
    formulario.instance.orden = None  # ConOrden: al final de sus hermanas
    if request.method == 'POST' and formulario.is_valid():
        nuevo = formulario.save()
        evento = {
            'catalogo': catalogo,
            'valor': nuevo.pk,
            'texto': nuevo.ruta,
            'opciones': modelo.en_orden_de_arbol(),
        }
        respuesta = HttpResponse(status=204)  # Nada que mostrar: el JavaScript cierra la ventana
        respuesta['HX-Trigger'] = json.dumps(
            {'bodega:creado': evento}
        )  # ASCII: va en un encabezado
        return respuesta
    contexto = {
        'formulario': formulario,
        'titulo': textos.nueva,
        'url': request.path,
    }
    return render(request, 'core/parciales/catalogo_dialogo.html', contexto)


@require_http_methods(['GET', 'POST'])
def quitar(request, catalogo, pk):
    modelo, _, textos = CATALOGOS[catalogo]
    return catalogos.quitar(request, get_object_or_404(modelo, pk=pk), textos)


def reordenar(modelo, ids):
    """Pone `ids` (todas las hermanas de un mismo lugar, en su orden nuevo) en ese orden.

    Devuelve el padre (None: el primer nivel). ValueError si no son exactamente las hermanas de
    un lugar: otra ventana pudo haber cambiado el árbol entretanto.
    """
    if not ids or len(set(ids)) != len(ids):
        raise ValueError
    with transaction.atomic():
        nodos = {n.pk: n for n in modelo.objects.select_for_update().filter(pk__in=ids)}
        padres = {n.padre_id for n in nodos.values()}
        if len(nodos) != len(ids) or len(padres) != 1:
            raise ValueError
        padre_id = padres.pop()
        if modelo.objects.filter(padre_id=padre_id).count() != len(ids):
            raise ValueError
        for orden, pk in enumerate(ids):
            nodos[pk].orden = orden
        modelo.objects.bulk_update(nodos.values(), ['orden'])
    return modelo.objects.get(pk=padre_id) if padre_id else None


@require_POST
def ordenar(request, catalogo):
    """Guarda el orden de unas hermanas al soltarlas o al usar subir y bajar (D-055).

    `orden`: sus ids separados por comas; `movido`: el que se movió, para decir dónde quedó.
    Con HTMX responde el texto para la región de estado.
    """
    modelo, _, textos = CATALOGOS[catalogo]
    try:
        ids = [int(pk) for pk in request.POST.get('orden', '').split(',')]
        padre = reordenar(modelo, ids)
    except ValueError:
        texto = format_html(
            'No se guardó el orden: las {} cambiaron en otra ventana. Recargue la página.',
            textos.plural,
        )
        exito = False
    else:
        lugar = format_html(' dentro de «{}»', padre.ruta) if padre else ' del primer nivel'
        movido = request.POST.get('movido', '')
        if movido.isdigit() and int(movido) in ids:
            nodo = modelo.objects.only('nombre').get(pk=movido)
            posicion = ids.index(int(movido)) + 1
            texto = format_html(
                'Se guardó el orden: «{}» quedó en el lugar {} de {}{}.',
                nodo.nombre,
                posicion,
                len(ids),
                lugar,
            )
        else:
            texto = format_html('Se guardó el orden de las {}{}.', textos.plural, lugar)
        exito = True
    if es_parcial(request):
        return HttpResponse(texto)
    (messages.success if exito else messages.error)(request, texto)
    return redirect(textos.ruta_lista)


@require_http_methods(['GET', 'POST'])
def agregar_adjunto(request, pk):
    """D-060: subir una foto o un documento a una ubicación."""
    return archivos.subir(request, ubicacion=get_object_or_404(Ubicacion, pk=pk))
