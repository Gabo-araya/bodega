"""Materiales y el inventario (D-022): instalar descuenta con un ajuste; factibilidad (FAC-1),
con los equivalentes de cada componente (FAC-4, D-044)."""

from dataclasses import dataclass, field

from django.db import transaction
from django.db.models import Case, Q, Value, When

from compras.models import LineaPedido
from core.pares import Pares
from inventario import equivalentes as equivalencias
from inventario.models import (
    ESTADOS_DISPONIBLES,
    AjusteInventario,
    Componente,
    Existencia,
    MotivoAjuste,
)
from proyectos.models import (
    EstadoObjetivo,
    EstadoProyecto,
    EstadoTarea,
    Material,
    Objetivo,
    Proyecto,
    Relacion,
    Situacion,
    Tarea,
)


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
    # FAC-4, D-044: [(equivalente con con_cantidades(), cuántas cubre)]
    cubierto: list = field(default_factory=list)

    @property
    def sin_equivalentes(self):
        return max(self.necesita - self.disponible, 0)

    @property
    def falta(self):
        """Lo que falta aun contando los equivalentes."""
        return max(self.sin_equivalentes - sum(n for _, n in self.cubierto), 0)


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


class Factibilidad(list):
    """Los faltantes de un proyecto, por componente (una lista, como antes de FAC-4)."""

    @property
    def faltan(self):
        """Lo que falta aun con los equivalentes: si está vacío, se puede armar."""
        return [f for f in self if f.falta]

    @property
    def cubiertos(self):
        """Lo que cubren, entero o en parte, los equivalentes (FAC-4)."""
        return [f for f in self if f.cubierto]


def _con_equivalentes(necesita):
    """Los equivalentes de lo necesario y las cantidades de todos: dos consultas."""
    equivalentes = equivalencias.mapa(necesita)
    todos = set(necesita).union(*equivalentes.values())
    return equivalentes, _con_cantidades(todos)


def _cubrir(necesita, cantidades, equivalentes):
    """FAC-4, D-044: {componente_id: [(equivalente_id, cuántas)]} para lo que falta.

    Cada equivalente aporta lo que le sobra después de lo que el mismo proyecto necesita de él,
    y lo que aporta a uno ya no lo aporta a otro: nada se cuenta dos veces. En orden de `pk`,
    para que el resultado no dependa del azar; no busca el mejor reparto posible.
    """
    sobra = {pk: max(c.disponible - necesita.get(pk, 0), 0) for pk, c in cantidades.items()}
    cubierto = {}
    for pk in sorted(necesita):
        falta = necesita[pk] - cantidades[pk].disponible
        for otro in sorted(equivalentes.get(pk, ())):
            if falta <= 0:
                break
            if n := min(falta, sobra[otro]):
                cubierto.setdefault(pk, []).append((otro, n))
                sobra[otro] -= n
                falta -= n
    return cubierto


def factibilidad(materiales):
    """FAC-1: lo que falta para armar el proyecto con lo disponible, por componente. Incluye lo
    que cubren los equivalentes (FAC-4), con `falta` en 0 si lo cubren entero."""
    necesita = _necesita(materiales)
    if not necesita:
        return Factibilidad()
    equivalentes, cantidades = _con_equivalentes(necesita)
    cubierto = _cubrir(necesita, cantidades, equivalentes)
    faltantes = [
        Faltante(
            cantidades[pk],
            n,
            cantidades[pk].disponible,
            cubierto=[(cantidades[e], c) for e, c in cubierto.get(pk, [])],
        )
        for pk, n in necesita.items()
        if n > cantidades[pk].disponible
    ]
    ultimas = ultimas_compras([f.componente.pk for f in faltantes])
    for f in faltantes:
        f.ultima_compra = ultimas.get(f.componente.pk)
    return Factibilidad(sorted(faltantes, key=lambda f: f.componente.nombre))


FALTA_POCO = 2  # FAC-2: «falta poco» es que falten 1 o 2 componentes distintos


def cuanto_falta(proyectos):
    """FAC-2: {pk del proyecto: cuántos componentes distintos le faltan} con lo disponible hoy.

    `proyectos`: pks o una consulta de proyectos (va como subconsulta). Cada proyecto se evalúa
    por separado: dos pueden competir por las mismas piezas. Solo aparecen los que tienen algo
    que revisar (materiales considerados o asignados): sin materiales no hay qué armar. Lo que
    falta se cubre con los equivalentes (FAC-4). Tres consultas en total, no una por proyecto.
    """
    materiales = Material.objects.filter(
        proyecto__in=proyectos, situacion__in=(Situacion.CONSIDERADO, Situacion.ASIGNADO)
    ).only('proyecto_id', 'componente_id', 'cantidad', 'situacion')
    por_proyecto = {}
    for m in materiales:
        por_proyecto.setdefault(m.proyecto_id, []).append(m)
    necesidades = {pk: _necesita(ms) for pk, ms in por_proyecto.items()}
    equivalentes, cantidades = _con_equivalentes(
        {c for necesita in necesidades.values() for c in necesita}
    )
    resultado = {}
    for pk, necesita in necesidades.items():
        cubierto = _cubrir(necesita, cantidades, equivalentes)  # FAC-4
        resultado[pk] = sum(
            1
            for c, n in necesita.items()
            if n - cantidades[c].disponible > sum(x for _, x in cubierto.get(c, []))
        )
    return resultado


def armables(proyectos, faltan=None):
    """BUS-2: los de `proyectos` que se pueden armar hoy (no les falta nada). `faltan`: lo que
    entregó cuanto_falta para ellos, si ya se calculó."""
    proyectos = list(proyectos)
    if faltan is None:
        faltan = cuanto_falta([p.pk for p in proyectos])
    return [p for p in proyectos if faltan.get(p.pk) == 0]


def por_actividad(proyectos):
    """D-086: en curso primero y abandonados al final; entre iguales, los modificados hace poco."""
    orden = Case(
        When(estado=EstadoProyecto.EN_CURSO, then=Value(0)),
        When(estado=EstadoProyecto.ABANDONADO, then=Value(2)),
        default=Value(1),
    )
    return proyectos.order_by(orden, '-modificado', '-pk')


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


# --- Proyectos relacionados y duplicar (PRY-9, PRY-10, D-045) ---

relacionados = Pares(Relacion, 'proyecto_a', 'proyecto_b')


def duplicar(original, nombre):
    """PRY-10: un proyecto nuevo, en «Idea», a partir de `original`, y relacionado con él.

    Copia el resumen, la descripción, el repositorio, las etiquetas, los objetivos que no se
    descartaron (como pendientes, sin cómo resultó), las tareas sin terminar (como pendientes)
    y todos los materiales como considerados: nada se reserva, el inventario no cambia. No
    copia la bitácora, los archivos ni la portada. Todo o nada.
    """
    with transaction.atomic():
        copia = Proyecto.objects.create(
            nombre=nombre,
            resumen=original.resumen,
            descripcion=original.descripcion,
            repositorio=original.repositorio,
        )
        copia.etiquetas.set(original.etiquetas.all())
        objetivos = {
            o.pk: Objetivo.objects.create(proyecto=copia, texto=o.texto, orden=o.orden)
            for o in original.objetivos.exclude(estado=EstadoObjetivo.DESCARTADO)
        }
        Tarea.objects.bulk_create(
            Tarea(
                proyecto=copia,
                objetivo=objetivos.get(t.objetivo_id),
                titulo=t.titulo,
                detalle=t.detalle,
                orden=t.orden,
            )
            for t in original.tareas.exclude(estado__in=(EstadoTarea.HECHA, EstadoTarea.DESCARTADA))
        )
        Material.objects.bulk_create(
            Material(
                proyecto=copia,
                componente_id=m.componente_id,
                cantidad=m.cantidad,
                rol=m.rol,
                nota=m.nota,
            )
            for m in original.materiales.all()
        )
        relacionados.marcar(original, copia, f'Copia de «{original.nombre}»'[:120])
    return copia
