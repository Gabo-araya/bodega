"""Pantalla de inicio (BUS-2): lo que está pasando en el taller, cada cosa con su enlace.

Cada lista es corta (LIMITE) y lleva a su sección completa. Los modelos se importan dentro de
resumen(): core no depende de las demás apps al cargarse (como core/busqueda.py).
"""

LIMITE = 5


def _primeros(consulta):
    """Los primeros LIMITE y si hay más, en una consulta."""
    objetos = list(consulta[: LIMITE + 1])
    return {'lista': objetos[:LIMITE], 'hay_mas': len(objetos) > LIMITE}


def resumen():
    from django.db.models import Count, F, Prefetch, Q

    from compras.models import ESTADOS_POR_RECIBIR, Pedido
    from inventario.models import Componente
    from proyectos.models import EntradaBitacora, EstadoProyecto, Material, Proyecto
    from proyectos.servicios import armables

    # FAC-1: lo que se puede armar se busca entre las ideas y lo que se está planificando.
    candidatos = Proyecto.objects.filter(
        estado__in=(EstadoProyecto.IDEA, EstadoProyecto.PLANIFICACION)
    ).prefetch_related(
        Prefetch(
            'materiales',
            queryset=Material.objects.only('proyecto_id', 'componente_id', 'cantidad', 'situacion'),
        )
    )
    return {
        'en_curso': _primeros(
            Proyecto.objects.filter(estado=EstadoProyecto.EN_CURSO).order_by('-modificado')
        ),
        'armables': armables(candidatos),
        'entradas': _primeros(EntradaBitacora.objects.select_related('proyecto')),
        'por_recibir': _primeros(
            Pedido.objects.filter(estado__in=ESTADOS_POR_RECIBIR)
            .select_related('tienda')
            .annotate(num_lineas=Count('lineas'))
            .order_by('fecha_compra', 'pk')
        ),
        'bajo_minimo': _primeros(
            Componente.objects.activos()
            .con_cantidades()
            .filter(Q(cantidad_minima__isnull=False) & Q(disponible__lt=F('cantidad_minima')))
            .order_by('nombre')
        ),
    }
