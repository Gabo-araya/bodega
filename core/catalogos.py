"""Catálogos que se editan en Config (D-054): categorías, ubicaciones y tiendas.

Lo común a los tres: la página para crear o editar uno, y la de quitarlo, que solo se puede si
nada lo usa. Lo que lo impide lo dice Django mismo (`Collector`): toda clave foránea con
`PROTECT` que apunte a él cuenta, también las que se agreguen después.
"""

from dataclasses import dataclass

from django.contrib import messages
from django.db import router, transaction
from django.db.models import ProtectedError
from django.db.models.deletion import Collector
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.text import capfirst


@dataclass(frozen=True)
class Textos:
    """Lo que dice cada catálogo: «categoría», «la», «categorías»…"""

    singular: str
    plural: str
    articulo: str  # «la» o «el»: «Se guardó la categoría…»
    nueva: str  # «Nueva categoría»
    ruta_lista: (
        str  # Nombre de la ruta de su lista (en Config o, las ubicaciones, en el inventario)
    )
    # Las migas de sus páginas, si no son Config › el catálogo: [(texto, nombre de ruta)].
    migas: tuple = ()
    seccion: str = 'Config'  # Para el título de la pestaña del navegador


def migas(textos):
    """Las migas de las páginas de un elemento del catálogo: Config › el catálogo, o las
    propias (las ubicaciones, desde la pestaña del inventario)."""
    if textos.migas:
        return [(texto, reverse(ruta)) for texto, ruta in textos.migas]
    return [('Config', reverse('config')), (capfirst(textos.plural), reverse(textos.ruta_lista))]


def impedimentos(objeto):
    """Lo que impide quitarlo, en palabras: ['3 componentes', '1 ubicación']. Vacío: se puede."""
    collector = Collector(using=router.db_for_write(type(objeto)))
    try:
        collector.collect([objeto])
    except ProtectedError as error:
        cuentas = {}
        for protegido in error.protected_objects:
            cuentas[protegido._meta] = cuentas.get(protegido._meta, 0) + 1
        return [
            f'{n} {meta.verbose_name if n == 1 else meta.verbose_name_plural}'
            for meta, n in sorted(cuentas.items(), key=lambda par: par[0].verbose_name)
        ]
    return []


def destino_local(request):
    """D-065: `?volver=` si es una dirección de este mismo sitio (una ruta que empieza con una
    sola /); si no, ''. Así no se puede usar para mandar a otro sitio (redirección abierta)."""
    destino = request.GET.get('volver', '')
    seguro = url_has_allowed_host_and_scheme(
        destino, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    )
    return destino if seguro and destino.startswith('/') and not destino.startswith('//') else ''


def editar(request, objeto, formulario, textos, extra=None):
    """Crear (objeto sin pk) o editar uno, con `formulario` ya construido (con POST o no).
    `extra`: más contexto para la página (los adjuntos de una ubicación, D-060).
    Con `?volver=`, guardar y cancelar vuelven ahí (D-065): p. ej., a la pestaña Ubicaciones del
    inventario, con sus filtros. El formulario se envía a la misma dirección: lo conserva."""
    volver = destino_local(request)
    if request.method == 'POST' and formulario.is_valid():
        guardado = formulario.save()
        messages.success(request, f'Se guardó {textos.articulo} {textos.singular} «{guardado}».')
        return redirect(volver or f'{reverse(textos.ruta_lista)}#nodo-{guardado.pk}')
    titulo = f'Editar «{objeto.nombre}»' if objeto.pk else textos.nueva
    contexto = {
        'formulario': formulario,
        'titulo': titulo,
        'migas': migas(textos),
        'volver': volver or reverse(textos.ruta_lista),
        'seccion': textos.seccion,
        **(extra or {}),
    }
    return render(request, 'core/catalogo_editar.html', contexto)


def quitar(request, objeto, textos):
    """GET: confirmar, o decir qué lo impide. POST: quitarlo, si nada lo usa."""
    impide = impedimentos(objeto)
    if request.method == 'POST' and not impide:
        nombre = str(objeto)
        try:
            with transaction.atomic():
                objeto.delete()
        except ProtectedError:  # Algo lo empezó a usar entre la revisión y el borrado
            impide = impedimentos(objeto)
        else:
            messages.success(request, f'Se quitó {textos.articulo} {textos.singular} «{nombre}».')
            return redirect(textos.ruta_lista)
    contexto = {
        'objeto': objeto,
        'textos': textos,
        'impide': impide,
        'migas': migas(textos),
        'volver': reverse(textos.ruta_lista),
        'seccion': textos.seccion,
    }
    return render(request, 'core/catalogo_quitar.html', contexto)
