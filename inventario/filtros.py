"""Filtros del inventario: la lista y, más adelante, su exportación (INV-8) usan los mismos."""

from django import forms
from django.db.models import F, Prefetch

from core.formularios import EstiloBootstrap
from core.listas import LARGO_BUSQUEDA, contiene
from core.models import Etiqueta
from inventario.models import Categoria, Componente, Existencia, Ubicacion, suma

STOCK_CON = 'con'
STOCK_SIN = 'sin'
STOCK_POCOS = 'pocos'
OPCIONES_STOCK = [
    ('', 'Todos'),
    (STOCK_CON, 'Con disponible'),
    (STOCK_SIN, 'Sin disponible'),
    (STOCK_POCOS, 'Bajo su mínimo'),
]


class FiltrosInventario(EstiloBootstrap, forms.Form):
    marcar_errores = False

    q = forms.CharField(
        label='Buscar',
        required=False,
        max_length=LARGO_BUSQUEDA,
        help_text='Nombre, modelo, fabricante o resumen.',
        widget=forms.TextInput(attrs={'type': 'search', 'autocomplete': 'off'}),
    )
    categoria = forms.TypedChoiceField(label='Categoría', required=False, coerce=int)
    ubicacion = forms.TypedChoiceField(label='Ubicación', required=False, coerce=int)
    stock = forms.ChoiceField(label='Disponible', required=False, choices=OPCIONES_STOCK)
    etiqueta = forms.TypedChoiceField(label='Etiqueta', required=False, coerce=int)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['etiqueta'].choices = [('', 'Todas')] + list(
            Etiqueta.objects.filter(componentes__isnull=False)
            .distinct()
            .values_list('pk', 'nombre')
        )
        self.fields['categoria'].choices = [('', 'Todas')] + Categoria.en_orden_de_arbol()
        self.fields['ubicacion'].choices = [('', 'Todas')] + Ubicacion.en_orden_de_arbol()


def filtrar_componentes(valores):
    """Componentes activos según los filtros, con sus cantidades y existencias precargadas."""
    consulta = Componente.objects.activos()

    if texto := valores['q']:
        consulta = consulta.filter(contiene(texto, 'nombre', 'modelo', 'fabricante', 'resumen'))
    if categoria := valores['categoria']:
        consulta = consulta.filter(categoria__in=Categoria.con_descendientes(categoria))
    if etiqueta := valores['etiqueta']:
        consulta = consulta.filter(etiquetas=etiqueta)
    if ubicacion := valores['ubicacion']:
        # Subconsulta: un join directo duplicaría filas y alteraría las sumas de cantidades.
        en_ubicacion = Existencia.objects.filter(
            ubicacion__in=Ubicacion.con_descendientes(ubicacion)
        )
        # D-070: cuántos hay ahí (con lo de adentro), para mostrarlo junto al total.
        consulta = consulta.filter(pk__in=en_ubicacion.values('componente')).annotate(
            en_ubicacion=suma(en_ubicacion)
        )

    consulta = consulta.con_cantidades()
    if valores['stock'] == STOCK_CON:
        consulta = consulta.filter(disponible__gt=0)
    elif valores['stock'] == STOCK_SIN:
        # Puede quedar bajo 0 si se dañó una pieza ya asignada a un proyecto (D-022).
        consulta = consulta.filter(disponible__lte=0)
    elif valores['stock'] == STOCK_POCOS:
        consulta = consulta.filter(disponible__lt=F('cantidad_minima'))  # NULL: sin mínimo

    existencias = Existencia.objects.select_related('ubicacion__padre__padre')
    return (
        consulta.select_related('categoria__padre__padre')
        .prefetch_related(Prefetch('existencias', queryset=existencias), 'etiquetas')
        .order_by('nombre', 'pk')
    )


class FiltrosUbicaciones(EstiloBootstrap, forms.Form):
    """D-063: los filtros de la pestaña Ubicaciones."""

    marcar_errores = False

    q = forms.CharField(
        label='Buscar',
        required=False,
        max_length=LARGO_BUSQUEDA,
        help_text='Nombre o descripción.',
        widget=forms.TextInput(attrs={'type': 'search', 'autocomplete': 'off'}),
    )
    dentro = forms.TypedChoiceField(label='Dentro de', required=False, coerce=int)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['dentro'].choices = [('', 'Todas')] + Ubicacion.en_orden_de_arbol()


def filtrar_ubicaciones(valores):
    """Las ubicaciones según los filtros, en el orden del árbol y con su ruta ya armada
    (`ruta_completa`), su foto (`foto_lista_id`: la de la estrella o la primera, D-067) y,
    **con lo que está dentro** (como «ver qué hay»), cuántos componentes distintos tiene
    (`componentes_n`) y cuántas unidades (`unidades`) (D-071). Tres consultas."""
    from archivos.models import foto_de_lista  # archivos depende de inventario, no al revés

    consulta = Ubicacion.objects.annotate(
        foto_lista_id=foto_de_lista('ubicacion', 'foto_id')
    ).order_by()
    if texto := valores['q']:
        consulta = consulta.filter(contiene(texto, 'nombre', 'descripcion'))
    if dentro := valores['dentro']:
        consulta = consulta.filter(pk__in=Ubicacion.con_descendientes(dentro))
    datos = {u.pk: u for u in consulta}
    componentes, unidades = _contenido_acumulado()
    lista = []
    for pk, ruta in Ubicacion.en_orden_de_arbol():
        if pk in datos:
            u = datos[pk]
            u.ruta_completa = ruta  # Sin subir por los padres de cada una
            u.componentes_n, u.unidades = len(componentes[pk]), unidades[pk]
            lista.append(u)
    return lista


def _contenido_acumulado():
    """({ubicación: componentes distintos}, {ubicación: unidades}), cada una con lo de las que
    están dentro de ella. Solo componentes activos, como el inventario. El árbol es chico: se suma
    en Python, subiendo cada existencia por sus padres."""
    padres = dict(Ubicacion.objects.values_list('pk', 'padre_id'))
    componentes = {pk: set() for pk in padres}
    unidades = dict.fromkeys(padres, 0)
    existencias = Existencia.objects.filter(componente__activo=True).values_list(
        'ubicacion_id', 'componente_id', 'cantidad'
    )
    for ubicacion, componente, cantidad in existencias:
        while ubicacion is not None:
            componentes[ubicacion].add(componente)
            unidades[ubicacion] += cantidad
            ubicacion = padres[ubicacion]
    return componentes, unidades
