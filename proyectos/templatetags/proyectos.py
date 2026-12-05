from django import template

from proyectos.models import EstadoProyecto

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
