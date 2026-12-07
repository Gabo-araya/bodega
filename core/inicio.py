"""Pantalla de inicio (BUS-2): lo que está pasando en el taller, cada cosa con su enlace.

Cada lista es corta (LIMITE) y lleva a su sección completa. Los modelos se importan dentro de
resumen(): core no depende de las demás apps al cargarse (como core/busqueda.py).
"""

from django.db import connection

LIMITE = 5


def _primeros(consulta):
    """Los primeros LIMITE y si hay más, en una consulta."""
    objetos = list(consulta[: LIMITE + 1])
    return {'lista': objetos[:LIMITE], 'hay_mas': len(objetos) > LIMITE}


def _cifras(**consultas):
    """R6, D-081: varias cuentas y sumas en una sola consulta.

    Cada valor es `(consulta, 'COUNT')` o `(consulta, 'SUM')`, con la columna a sumar anotada
    como `v`. Cada consulta la arma el ORM (con sus parámetros); aquí solo se envuelven.
    """
    partes, parametros = [], []
    for consulta, funcion in consultas.values():
        sql, p = consulta.order_by().values('v').query.sql_with_params()
        cuenta = {'COUNT': 'COUNT(*)', 'SUM': 'COALESCE(SUM(t.v), 0)'}[funcion]
        # Sin datos del usuario en el texto: el SQL lo arma el ORM y los valores van aparte.
        partes.append(f'(SELECT {cuenta} FROM ({sql}) AS t)')  # noqa: S608
        parametros.extend(p)
    with connection.cursor() as cursor:
        cursor.execute('SELECT ' + ', '.join(partes), parametros)
        return dict(zip(consultas, cursor.fetchone(), strict=True))


def resumen():
    from django.db.models import Count, F, Q

    from compras.models import ESTADOS_POR_RECIBIR, Pedido, PorComprar
    from inventario.models import Componente, Existencia
    from proyectos.models import EntradaBitacora, EstadoProyecto, Proyecto
    from proyectos.servicios import armables

    # FAC-1: lo que se puede armar se busca entre las ideas y lo que se está planificando.
    candidatos = Proyecto.objects.filter(
        estado__in=(EstadoProyecto.IDEA, EstadoProyecto.PLANIFICACION)
    )
    en_curso = Proyecto.objects.filter(estado=EstadoProyecto.EN_CURSO)
    por_recibir = Pedido.objects.filter(estado__in=ESTADOS_POR_RECIBIR)
    bajo_minimo = (
        Componente.objects.activos()
        .con_cantidades()
        .filter(Q(cantidad_minima__isnull=False) & Q(disponible__lt=F('cantidad_minima')))
    )
    return {
        # R6: los números del taller, cada uno con su enlace (la lista de las mismas cosas).
        'cifras': _cifras(
            componentes=(Componente.objects.activos().annotate(v=F('pk')), 'COUNT'),
            unidades=(
                Existencia.objects.filter(componente__activo=True).annotate(v=F('cantidad')),
                'SUM',
            ),
            por_comprar=(PorComprar.objects.annotate(v=F('pk')), 'COUNT'),
            por_recibir=(por_recibir.annotate(v=F('pk')), 'COUNT'),
            en_curso=(en_curso.annotate(v=F('pk')), 'COUNT'),
            bajo_minimo=(bajo_minimo.annotate(v=F('pk')), 'COUNT'),
        ),
        'en_curso': _primeros(en_curso.order_by('-modificado')),
        'armables': armables(candidatos),
        'entradas': _primeros(EntradaBitacora.objects.select_related('proyecto')),
        'por_recibir': _primeros(
            por_recibir.select_related('tienda')
            .annotate(num_lineas=Count('lineas'))
            .order_by('fecha_compra', 'pk')
        ),
        'bajo_minimo': _primeros(bajo_minimo.order_by('nombre')),
    }
