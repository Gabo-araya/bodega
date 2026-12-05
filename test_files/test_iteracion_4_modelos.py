"""Iteración 4, paso 1: modelos de proyectos, disponible con reservas (D-022), etiquetas,
portada (D-023), ajustes y adjuntos de proyecto."""

import io

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from PIL import Image

from archivos.models import Adjunto
from archivos.servicios import crear_adjunto
from core.models import Etiqueta
from inventario.models import (
    AjusteInventario,
    Categoria,
    Componente,
    EstadoExistencia,
    Existencia,
    Ubicacion,
)
from proyectos.models import (
    CambioEstado,
    EstadoProyecto,
    Material,
    Objetivo,
    Proyecto,
    Situacion,
    Tarea,
)

pytestmark = pytest.mark.django_db


def foto_png():
    datos = io.BytesIO()
    Image.new('RGB', (20, 10), 'red').save(datos, format='PNG')
    return SimpleUploadedFile('f.png', datos.getvalue())


@pytest.fixture
def c3():
    caja = Ubicacion.objects.create(nombre='Caja 1')
    c = Componente.objects.create(
        nombre='ESP32-C3', categoria=Categoria.objects.get(nombre='ESP32')
    )
    Existencia.objects.create(componente=c, ubicacion=caja, cantidad=5)
    Existencia.objects.create(
        componente=c, ubicacion=caja, cantidad=2, estado=EstadoExistencia.DANADO
    )
    return c


def cantidades(c):
    return Componente.objects.con_cantidades().get(pk=c.pk)


def test_asignado_reserva_y_considerado_no(c3):
    riego = Proyecto.objects.create(nombre='Riego')
    otro = Proyecto.objects.create(nombre='Estación')
    Material.objects.create(proyecto=riego, componente=c3, cantidad=2, situacion=Situacion.ASIGNADO)
    Material.objects.create(proyecto=otro, componente=c3, cantidad=1, situacion=Situacion.ASIGNADO)
    Material.objects.create(proyecto=otro, componente=c3, cantidad=9)  # Considerado
    c = cantidades(c3)
    # Sin joins que multipliquen: 7 en total, 5 en buen estado, 3 reservados.
    assert (c.total, c.en_buen_estado, c.asignado, c.disponible) == (7, 5, 3, 2)


def test_abandonado_no_reserva(c3):
    p = Proyecto.objects.create(nombre='Riego')
    Material.objects.create(proyecto=p, componente=c3, cantidad=2, situacion=Situacion.ASIGNADO)
    p.estado = EstadoProyecto.ABANDONADO
    p.save()
    assert cantidades(c3).disponible == 5


def test_sin_disponible_incluye_negativos(cliente_admin, c3):
    p = Proyecto.objects.create(nombre='Riego')
    Material.objects.create(proyecto=p, componente=c3, cantidad=6, situacion=Situacion.ASIGNADO)
    assert cantidades(c3).disponible == -1
    assert 'ESP32-C3' in cliente_admin.get('/inventario/?stock=sin').content.decode()


def test_cambios_de_estado_quedan_registrados():
    p = Proyecto.objects.create(nombre='Riego')
    p.save()  # Sin cambio: no registra
    p.estado = EstadoProyecto.EN_CURSO
    p.save()
    cambios = list(CambioEstado.objects.values_list('anterior', 'nuevo'))
    assert cambios == [('idea', 'en_curso'), ('', 'idea')]
    # Uno cargado de la base sabe su estado guardado.
    p = Proyecto.objects.get(pk=p.pk)
    p.save()
    assert CambioEstado.objects.count() == 2


def test_etiqueta_unica_sin_mayusculas():
    Etiqueta.objects.create(nombre='WiFi')
    with pytest.raises(ValidationError):
        Etiqueta(nombre='wifi').full_clean()
    with pytest.raises(IntegrityError), transaction.atomic():
        Etiqueta.objects.create(nombre='WIFI')


def test_tarea_con_objetivo_de_otro_proyecto():
    a = Proyecto.objects.create(nombre='A')
    b = Proyecto.objects.create(nombre='B')
    objetivo = Objetivo.objects.create(proyecto=a, texto='Medir humedad')
    with pytest.raises(ValidationError, match='de este proyecto'):
        Tarea(proyecto=b, objetivo=objetivo, titulo='Soldar').full_clean()


def test_portada_debe_ser_foto_del_proyecto():
    a = Proyecto.objects.create(nombre='A')
    b = Proyecto.objects.create(nombre='B')
    foto = crear_adjunto(foto_png(), proyecto=a, titulo='Armado')
    manual = crear_adjunto(SimpleUploadedFile('m.pdf', b'%PDF-1.4\n'), proyecto=a, titulo='Hoja')
    a.portada = foto
    a.full_clean()
    for mala, duena in ((manual, a), (foto, b)):
        duena.portada = mala
        with pytest.raises(ValidationError, match='portada'):
            duena.full_clean()


def test_adjunto_de_un_solo_dueno(c3):
    p = Proyecto.objects.create(nombre='A')
    foto = crear_adjunto(foto_png(), proyecto=p, titulo='Armado')
    assert foto.dueno == p
    with pytest.raises(IntegrityError), transaction.atomic():
        Adjunto.objects.filter(pk=foto.pk).update(componente=c3)


def test_ajuste_sin_diferencia_no_vale(c3):
    caja = Ubicacion.objects.get(nombre='Caja 1')
    with pytest.raises(IntegrityError), transaction.atomic():
        AjusteInventario.objects.create(
            componente=c3, ubicacion=caja, estado='nuevo', diferencia=0, motivo='Nada'
        )


def test_admin_de_proyectos(cliente_admin, c3):
    p = Proyecto.objects.create(nombre='Riego')
    Material.objects.create(proyecto=p, componente=c3, cantidad=2)
    for url in (
        '/admin/proyectos/proyecto/',
        f'/admin/proyectos/proyecto/{p.pk}/change/',
        '/admin/core/etiqueta/',
        '/admin/inventario/ajusteinventario/',
    ):
        assert cliente_admin.get(url).status_code == 200, url
    assert cliente_admin.get('/admin/inventario/ajusteinventario/add/').status_code == 403
