"""Materiales y el inventario (D-022): instalar descuenta con un ajuste; factibilidad (FAC-1)."""

from dataclasses import dataclass, field

from django.db import transaction
from django.db.models import Q

from compras.models import LineaPedido
from inventario.models import (
    ESTADOS_DISPONIBLES,
    AjusteInventario,
    Componente,
    Existencia,
    MotivoAjuste,
)
from proyectos.models import EstadoProyecto, Material, Situacion


class NoSePuedeInstalar(Exception):
    """El mensaje está escrito para el usuario."""


def instalar(material_pk, existencia_pk):
    """Descuenta el material de una existencia en buen estado y lo deja instalado.

    En una transacción, con el material y la existencia bloqueados: dos envíos seguidos no
    descuentan dos veces. Un material asignado ya tenía su reserva; uno considerado necesita
    que haya disponible, para no dejar sin piezas a lo que otros proyectos tienen asignado.
    """
    with transaction.atomic():
        material = (
            Material.objects.select_for_update(of=('self',))
            .select_related('proyecto', 'componente')
            .get(pk=material_pk)
        )
        if material.situacion == Situacion.INSTALADO:
            raise NoSePuedeInstalar('Ese material ya estaba instalado.')
        existencia = (
            Existencia.objects.select_for_update()
            .filter(componente=material.componente_id, estado__in=ESTADOS_DISPONIBLES)
            .filter(pk=existencia_pk)
            .first()
        )
        if existencia is None:
            raise NoSePuedeInstalar('Elija una ubicación con unidades nuevas o usadas.')
        if existencia.cantidad < material.cantidad:
            raise NoSePuedeInstalar(
                f'En esa ubicación hay {existencia.cantidad} y el material pide '
                f'{material.cantidad}.'
            )
        if material.situacion == Situacion.CONSIDERADO:
            disponible = Componente.objects.con_cantidades().get(pk=material.componente_id)
            if disponible.disponible < material.cantidad:
                raise NoSePuedeInstalar(
                    f'Solo hay {max(disponible.disponible, 0)} disponibles: el resto está '
                    'reservado en otros proyectos.'
                )
        existencia.cantidad -= material.cantidad
        existencia.save(update_fields=['cantidad', 'modificado'])
        AjusteInventario.objects.create(
            componente=material.componente,
            ubicacion_id=existencia.ubicacion_id,
            estado=existencia.estado,
            diferencia=-material.cantidad,
            motivo=MotivoAjuste.INSTALADO,
            nota=f'En «{material.proyecto}»'[:200],
            material=material,
        )
        material.situacion = Situacion.INSTALADO
        material.save(update_fields=['situacion', 'modificado'])
        return material


@dataclass
class Faltante:
    componente: Componente
    necesita: int  # Lo considerado, sin reservar
    disponible: int
    ultima_compra: LineaPedido | None = None

    @property
    def falta(self):
        return max(self.necesita - self.disponible, 0)


def _necesita(materiales):
    """{componente_id: cuánto falta reservar}. Lo asignado ya está reservado (0: solo se revisa
    que el disponible no haya bajado de 0 porque se dañó algo reservado); lo instalado ya está
    en el proyecto."""
    necesita = {}
    for m in materiales:
        if m.situacion == Situacion.CONSIDERADO:
            necesita[m.componente_id] = necesita.get(m.componente_id, 0) + m.cantidad
        elif m.situacion == Situacion.ASIGNADO:
            necesita.setdefault(m.componente_id, 0)
    return necesita


def _con_cantidades(componentes):
    return Componente.objects.con_cantidades().in_bulk(list(componentes))


def factibilidad(materiales):
    """FAC-1: lo que falta para armar el proyecto con lo disponible, por componente."""
    necesita = _necesita(materiales)
    if not necesita:
        return []
    cantidades = _con_cantidades(necesita)
    faltantes = [
        Faltante(cantidades[pk], n, cantidades[pk].disponible)
        for pk, n in necesita.items()
        if n > cantidades[pk].disponible
    ]
    ultimas = ultimas_compras([f.componente.pk for f in faltantes])
    for f in faltantes:
        f.ultima_compra = ultimas.get(f.componente.pk)
    return sorted(faltantes, key=lambda f: f.componente.nombre)


FALTA_POCO = 2  # FAC-2: «falta poco» es que falten 1 o 2 componentes distintos


def cuanto_falta(proyectos):
    """FAC-2: {pk del proyecto: cuántos componentes distintos le faltan} con lo disponible hoy.

    `proyectos`: pks o una consulta de proyectos (va como subconsulta). Cada proyecto se evalúa
    por separado: dos pueden competir por las mismas piezas. Solo aparecen los que tienen algo
    que revisar (materiales considerados o asignados): sin materiales no hay qué armar. Dos
    consultas en total, no una por proyecto.
    """
    materiales = Material.objects.filter(
        proyecto__in=proyectos, situacion__in=(Situacion.CONSIDERADO, Situacion.ASIGNADO)
    ).only('proyecto_id', 'componente_id', 'cantidad', 'situacion')
    por_proyecto = {}
    for m in materiales:
        por_proyecto.setdefault(m.proyecto_id, []).append(m)
    necesidades = {pk: _necesita(ms) for pk, ms in por_proyecto.items()}
    cantidades = _con_cantidades({c for necesita in necesidades.values() for c in necesita})
    return {
        pk: sum(1 for c, n in necesita.items() if n > cantidades[c].disponible)
        for pk, necesita in necesidades.items()
    }


def armables(proyectos):
    """BUS-2: los de `proyectos` que se pueden armar hoy (no les falta nada)."""
    proyectos = list(proyectos)
    faltan = cuanto_falta([p.pk for p in proyectos])
    return [p for p in proyectos if faltan.get(p.pk) == 0]


def ultimas_compras(componentes):
    """FAC-3: {componente_id: la última línea de pedido con enlace}, en una sola consulta."""
    if not componentes:
        return {}
    lineas = (
        LineaPedido.objects.filter(componente__in=componentes)
        .exclude(url_producto='')
        .select_related('pedido__tienda')
        # componente_id, no componente: este ordenaría por el nombre (Meta.ordering) y
        # DISTINCT ON exige el mismo orden.
        .order_by('componente_id', '-pedido__fecha_compra', '-pk')
        .distinct('componente_id')
    )
    return {linea.componente_id: linea for linea in lineas}


# --- Lista de compras calculada (FAC-6, D-026) ---

# Los proyectos cuyos materiales considerados entran a la lista de compras.
ESTADOS_QUE_COMPRAN = (EstadoProyecto.IDEA, EstadoProyecto.PLANIFICACION, EstadoProyecto.EN_CURSO)


@dataclass
class PorComprarCalculado:
    componente: Componente  # Con con_cantidades() y por_comprar
    proyectos: list = field(default_factory=list)  # [(proyecto, cantidad considerada)]
    ultima_compra: LineaPedido | None = None

    @property
    def para_proyectos(self):
        return sum(n for _, n in self.proyectos)

    @property
    def minimo(self):
        return self.componente.cantidad_minima or 0

    @property
    def anotado(self):
        anotacion = getattr(self.componente, 'por_comprar', None)
        return anotacion.cantidad if anotacion else 0

    @property
    def calculado(self):
        """Lo que falta para los proyectos y para llegar al mínimo, con lo disponible hoy."""
        return max(self.para_proyectos + self.minimo - self.componente.disponible, 0)

    @property
    def comprar(self):
        # D-026: el mayor, no la suma: lo anotado suele cubrir la misma falta.
        return max(self.calculado, self.anotado)


def lista_de_compras():
    """FAC-6: lo que hay que comprar, por componente, con el porqué de cada cantidad."""
    considerados = (
        Material.objects.filter(
            situacion=Situacion.CONSIDERADO, proyecto__estado__in=ESTADOS_QUE_COMPRAN
        )
        .select_related('proyecto')
        .order_by('proyecto__nombre')
    )
    por_componente = {}
    for m in considerados:
        por_componente.setdefault(m.componente_id, {})
        proyectos = por_componente[m.componente_id]
        proyectos[m.proyecto] = proyectos.get(m.proyecto, 0) + m.cantidad
    candidatos = (
        Componente.objects.con_cantidades()
        .select_related('por_comprar')
        .filter(
            Q(pk__in=list(por_componente))
            | Q(cantidad_minima__isnull=False)
            | Q(por_comprar__isnull=False)
        )
        .order_by('nombre', 'pk')
    )
    filas = [PorComprarCalculado(c, list(por_componente.get(c.pk, {}).items())) for c in candidatos]
    filas = [f for f in filas if f.comprar > 0]
    ultimas = ultimas_compras([f.componente.pk for f in filas])
    for f in filas:
        f.ultima_compra = ultimas.get(f.componente.pk)
    return filas
