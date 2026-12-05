from django import template

from proyectos.models import EstadoObjetivo, EstadoProyecto, EstadoTarea, Situacion, TipoEntrada

register = template.Library()

CLASES_ESTADO = {
    EstadoProyecto.IDEA: 'bg-body-tertiary text-body border',  # Se adapta al tema
    EstadoProyecto.PLANIFICACION: 'text-bg-info',
    EstadoProyecto.EN_CURSO: 'text-bg-primary',
    EstadoProyecto.EN_PAUSA: 'text-bg-warning',
    EstadoProyecto.FUNCIONANDO: 'text-bg-success',
    EstadoProyecto.ABANDONADO: 'text-bg-secondary',
}


@register.filter
def clase_estado_proyecto(estado):
    return CLASES_ESTADO.get(estado, 'text-bg-secondary')


CLASES_AVANCE = {
    EstadoObjetivo.PENDIENTE: 'bg-body-tertiary text-body border',
    EstadoObjetivo.CUMPLIDO: 'text-bg-success',
    EstadoObjetivo.DESCARTADO: 'text-bg-secondary',
    EstadoTarea.EN_CURSO: 'text-bg-primary',
    EstadoTarea.HECHA: 'text-bg-success',
    EstadoTarea.DESCARTADA: 'text-bg-secondary',
}


@register.filter
def clase_avance(estado):
    """Insignia del estado de un objetivo o una tarea."""
    return CLASES_AVANCE.get(estado, 'bg-body-tertiary text-body border')


CLASES_SITUACION = {
    Situacion.CONSIDERADO: 'bg-body-tertiary text-body border',
    Situacion.ASIGNADO: 'text-bg-primary',
    Situacion.INSTALADO: 'text-bg-success',
}


@register.filter
def clase_situacion(situacion):
    return CLASES_SITUACION.get(situacion, 'text-bg-secondary')


# BIT-2: cada tipo con su ícono y su texto; el color solo acompaña.
TIPOS_DE_ENTRADA = {
    TipoEntrada.AVANCE: ('text-bg-primary', 'bi-arrow-right-circle'),
    TipoEntrada.ERROR: ('text-bg-danger', 'bi-bug'),
    TipoEntrada.ACIERTO: ('text-bg-success', 'bi-check-circle'),
    TipoEntrada.APRENDIZAJE: ('text-bg-info', 'bi-lightbulb'),
    TipoEntrada.DECISION: ('text-bg-warning', 'bi-signpost-split'),
    TipoEntrada.NOTA: ('bg-body-tertiary text-body border', 'bi-journal-text'),
}


@register.inclusion_tag('proyectos/parciales/tipo_entrada.html')
def tipo_entrada(entrada):
    clase, icono = TIPOS_DE_ENTRADA.get(entrada.tipo, ('text-bg-secondary', 'bi-journal'))
    return {'clase': clase, 'icono': icono, 'nombre': entrada.get_tipo_display()}
