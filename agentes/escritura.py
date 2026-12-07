"""Las herramientas de escritura de la API (iteración 13, paso 4; D-069): crear y editar, **nunca
eliminar**. Solo con un token de escritura.

Cada una usa el mismo formulario y el mismo servicio que la página: las reglas (motivos que
sacan, «Otro» con nota, citas del mismo proyecto, la existencia bloqueada al ajustar) son las
mismas para una persona y para un agente. Lo que cambia queda en la auditoría a nombre de quien
creó el token, y la llamada en el historial de agentes.
"""

from django.db import transaction

from agentes.api import ErrorApi, _obtener, _url, cuerpo, herramienta, validar
from agentes.models import Permiso


def _componente(datos):
    from inventario.models import Componente

    pk = datos.get('componente')
    if not isinstance(pk, int):
        raise ErrorApi(400, 'Falta «componente» (su id, un número).')
    return _obtener(Componente.objects.all(), pk, 'el componente')


@herramienta(
    'anotar_por_comprar',
    'POST /api/v1/por-comprar/anotar/ {"componente": 1, "cantidad": 5, "nota": "..."}',
    'Anota un componente en «por comprar», o cambia su cantidad y nota si ya estaba.',
    permiso=Permiso.ESCRITURA,
    metodo='POST',
)
def anotar_por_comprar(request):
    from compras.formularios import FormularioPorComprar
    from compras.models import PorComprar

    datos = cuerpo(request)
    componente = _componente(datos)
    item = PorComprar.objects.filter(componente=componente).first() or PorComprar(
        componente=componente
    )
    ya_estaba = item.pk is not None
    validar(FormularioPorComprar(datos, instance=item)).save()
    resumen = f'{componente.nombre}: {item.cantidad} por comprar'
    return {
        'componente': componente.nombre,
        'cantidad': item.cantidad,
        'nota': item.nota,
        'ya_estaba': ya_estaba,
        'url': _url(request, componente),
    }, resumen


@herramienta(
    'nueva_entrada',
    'POST /api/v1/proyectos/1/bitacora/nueva/ {"tipo": "avance", "titulo": "...", '
    '"texto": "...", "componentes": [3]}',
    'Agrega una entrada a la bitácora de un proyecto. tipo: avance, error (con sintoma, causa y '
    'solucion), acierto, aprendizaje, decision o nota. componentes: ids de sus materiales. '
    'Sin fecha, ahora. Nunca queda publicable.',
    permiso=Permiso.ESCRITURA,
    metodo='POST',
)
def nueva_entrada(request, pk):
    from proyectos.formularios import FormularioEntrada
    from proyectos.models import EntradaBitacora, Proyecto

    datos = cuerpo(request)
    proyecto = _obtener(Proyecto.objects.all(), pk, 'el proyecto')
    entrada = EntradaBitacora(proyecto=proyecto)
    # Sin fecha, ahora. Nunca publicable: qué se publica lo decide una persona.
    datos = {'fecha': '', **datos, 'publicable': False}
    formulario = FormularioEntrada(datos, instance=entrada)
    formulario.fields['fecha'].required = False
    validar(formulario)
    if not formulario.cleaned_data.get('fecha'):
        formulario.instance.fecha = EntradaBitacora._meta.get_field('fecha').get_default()
    guardada = formulario.save()
    return {
        'id': guardada.pk,
        'titulo': str(guardada),
        'tipo': guardada.get_tipo_display(),
        'fecha': guardada.fecha.isoformat(),
        'url': _url(request, guardada),
    }, f'{proyecto.nombre}: «{guardada}»'


@herramienta(
    'ajustar',
    'POST /api/v1/existencias/7/ajustar/ {"sentido": "salen", "cantidad": 2, "motivo": "usado", '
    '"nota": "..."}',
    'Suma o resta unidades a una existencia (su id viene en «donde» de componentes y de la ficha) '
    'y deja el ajuste con su motivo: perdido, roto, regalado, usado, conteo u otro. La nota es '
    'obligatoria: cuente por qué.',
    permiso=Permiso.ESCRITURA,
    metodo='POST',
)
def ajustar(request, pk):
    from inventario.formularios import FormularioAjuste
    from inventario.models import Existencia
    from inventario.servicios import NoSePuedeAjustar
    from inventario.servicios import ajustar as ajustar_existencia

    datos = cuerpo(request)
    existencia = _obtener(
        Existencia.objects.select_related('componente', 'ubicacion'), pk, 'la existencia'
    )
    formulario = validar(FormularioAjuste(datos))
    if not formulario.cleaned_data['nota']:
        # Un agente siempre explica: la persona lo lee después en los ajustes de la ficha.
        raise ErrorApi(400, 'Datos inválidos.', {'nota': ['Cuente por qué cambia la cantidad.']})
    try:
        with transaction.atomic():
            ajuste = ajustar_existencia(
                existencia.pk,
                formulario.diferencia,
                formulario.cleaned_data['motivo'],
                formulario.cleaned_data['nota'],
            )
    except NoSePuedeAjustar as error:
        raise ErrorApi(400, str(error)) from None
    existencia.refresh_from_db()
    c = existencia.componente
    return {
        'componente': c.nombre,
        'ubicacion': existencia.ubicacion.ruta,
        'diferencia': ajuste.diferencia,
        'motivo': ajuste.get_motivo_display(),
        'queda': existencia.cantidad,
        'url': _url(request, c),
    }, f'{c.nombre} en {existencia.ubicacion.ruta}: {ajuste.diferencia:+d} ({ajuste.motivo})'
