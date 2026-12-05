"""Iteración 4, paso 4: materiales, instalar con ajuste, factibilidad y "en qué proyectos se
usa" (PRY-5, FAC-1, FAC-3, FAC-5, D-022)."""

from datetime import date
from decimal import Decimal

import pytest

from compras.models import LineaPedido, Moneda, Pedido, Tienda
from core.filas import MAXIMO_FILAS
from inventario.models import (
    AjusteInventario,
    Categoria,
    Componente,
    EstadoExistencia,
    Existencia,
    Ubicacion,
)
from proyectos.models import EstadoProyecto, Material, Proyecto, Situacion
from proyectos.servicios import NoSePuedeInstalar, factibilidad, instalar

pytestmark = pytest.mark.django_db


@pytest.fixture
def caja():
    return Ubicacion.objects.create(nombre='Caja 1')


@pytest.fixture
def c3(caja):
    c = Componente.objects.create(
        nombre='ESP32-C3', categoria=Categoria.objects.get(nombre='ESP32')
    )
    Existencia.objects.create(componente=c, ubicacion=caja, cantidad=3)
    Existencia.objects.create(
        componente=c, ubicacion=caja, cantidad=4, estado=EstadoExistencia.DANADO
    )
    return c


@pytest.fixture
def riego():
    return Proyecto.objects.create(nombre='Riego')


def disponible(c):
    return Componente.objects.con_cantidades().get(pk=c.pk).disponible


def filas(*materiales, iniciales=0):
    datos = {
        'materiales-TOTAL_FORMS': str(len(materiales)),
        'materiales-INITIAL_FORMS': str(iniciales),
        'materiales-MIN_NUM_FORMS': '0',
        'materiales-MAX_NUM_FORMS': str(MAXIMO_FILAS),
    }
    for i, m in enumerate(materiales):
        datos |= {f'materiales-{i}-{k}': v for k, v in m.items()}
    return datos


def url(proyecto, resto=''):
    return f'/proyectos/{proyecto.pk}/materiales/{resto}'


# --- Formulario ---


def test_asignar_reserva(cliente_admin, riego, c3):
    r = cliente_admin.post(
        url(riego, 'editar/'),
        filas({'componente': c3.pk, 'cantidad': '2', 'situacion': 'asignado', 'rol': 'Cerebro'}),
    )
    assert r['Location'] == url(riego)
    assert disponible(c3) == 1


def test_no_se_asigna_mas_de_lo_disponible(cliente_admin, riego, c3):
    otro = Proyecto.objects.create(nombre='Otro')
    Material.objects.create(proyecto=otro, componente=c3, cantidad=2, situacion=Situacion.ASIGNADO)
    # Quedan 1 disponible: dos filas que suman 2 no caben (las dañadas no cuentan).
    html = cliente_admin.post(
        url(riego, 'editar/'),
        filas(
            {'componente': c3.pk, 'cantidad': '1', 'situacion': 'asignado'},
            {'componente': c3.pk, 'cantidad': '1', 'situacion': 'asignado'},
        ),
    ).content.decode()
    assert 'No alcanza para asignar 2: hay 1 disponibles para este proyecto' in html
    assert not riego.materiales.exists()
    # Como considerado sí se guarda: no reserva nada.
    cliente_admin.post(
        url(riego, 'editar/'),
        filas({'componente': c3.pk, 'cantidad': '5', 'situacion': 'considerado'}),
    )
    assert riego.materiales.count() == 1


def test_lo_propio_ya_reservado_cuenta_al_editar(cliente_admin, riego, c3):
    m = Material.objects.create(proyecto=riego, componente=c3, cantidad=3, situacion='asignado')
    assert disponible(c3) == 0
    r = cliente_admin.post(
        url(riego, 'editar/'),
        filas(
            {
                'id': m.pk,
                'componente': c3.pk,
                'cantidad': '3',
                'situacion': 'asignado',
                'rol': 'Nuevo rol',
            },
            iniciales=1,
        ),
    )
    assert r.status_code == 302
    m.refresh_from_db()
    assert m.rol == 'Nuevo rol'


def test_instalados_no_se_editan(cliente_admin, riego, c3):
    Material.objects.create(proyecto=riego, componente=c3, cantidad=1, situacion='instalado')
    html = cliente_admin.get(url(riego, 'editar/')).content.decode()
    assert 'name="materiales-INITIAL_FORMS" value="0"' in html
    assert 'value="instalado"' not in html


def test_formulario_en_consultas_acotadas(cliente_admin, riego, c3, django_assert_max_num_queries):
    Material.objects.create(proyecto=riego, componente=c3, cantidad=1)
    with django_assert_max_num_queries(10):  # Los componentes, una vez para todas las filas
        cliente_admin.get(url(riego, 'editar/'))


# --- Instalar ---


def test_instalar_descuenta_con_ajuste(cliente_admin, riego, c3):
    m = Material.objects.create(proyecto=riego, componente=c3, cantidad=2, situacion='asignado')
    nueva = c3.existencias.get(estado='nuevo')
    html = cliente_admin.get(url(riego, f'{m.pk}/instalar/')).content.decode()
    assert 'hay 3' in html and 'dañado' not in html  # Solo ubicaciones en buen estado
    r = cliente_admin.post(url(riego, f'{m.pk}/instalar/'), {'existencia': nueva.pk})
    assert r['Location'] == url(riego)
    nueva.refresh_from_db()
    m.refresh_from_db()
    assert (nueva.cantidad, m.situacion) == (1, 'instalado')
    ajuste = AjusteInventario.objects.get()
    assert (ajuste.diferencia, ajuste.material, ajuste.motivo) == (-2, m, 'instalado')
    assert ajuste.nota == 'En «Riego»'  # D-037: el motivo es de una lista; el detalle, nota
    assert disponible(c3) == 1  # Ya no reserva: salió del inventario
    # Un segundo envío no descuenta de nuevo.
    cliente_admin.post(url(riego, f'{m.pk}/instalar/'), {'existencia': nueva.pk})
    nueva.refresh_from_db()
    assert nueva.cantidad == 1 and AjusteInventario.objects.count() == 1


def test_instalar_considerado_respeta_reservas_ajenas(riego, c3):
    otro = Proyecto.objects.create(nombre='Otro')
    Material.objects.create(proyecto=otro, componente=c3, cantidad=2, situacion='asignado')
    m = Material.objects.create(proyecto=riego, componente=c3, cantidad=2)
    with pytest.raises(NoSePuedeInstalar, match='reservado en otros proyectos'):
        instalar(m.pk, c3.existencias.get(estado='nuevo').pk)


def test_no_se_instala_desde_danadas_ni_de_otro_componente(riego, c3, caja):
    m = Material.objects.create(proyecto=riego, componente=c3, cantidad=1)
    with pytest.raises(NoSePuedeInstalar):
        instalar(m.pk, c3.existencias.get(estado='danado').pk)
    otro = Componente.objects.create(nombre='BME280', categoria=c3.categoria)
    ajena = Existencia.objects.create(componente=otro, ubicacion=caja, cantidad=9)
    with pytest.raises(NoSePuedeInstalar):
        instalar(m.pk, ajena.pk)
    assert not AjusteInventario.objects.exists()


def test_instalar_sin_ubicacion_que_alcance(cliente_admin, riego, c3):
    m = Material.objects.create(proyecto=riego, componente=c3, cantidad=5)
    html = cliente_admin.get(url(riego, f'{m.pk}/instalar/')).content.decode()
    assert 'No hay ninguna ubicación con 5 unidades' in html


def test_instalar_de_otro_proyecto_da_404(cliente_admin, riego, c3):
    m = Material.objects.create(
        proyecto=Proyecto.objects.create(nombre='B'), componente=c3, cantidad=1
    )
    assert cliente_admin.get(url(riego, f'{m.pk}/instalar/')).status_code == 404


# --- Factibilidad (FAC-1, FAC-3) y pestaña ---


def test_factibilidad(riego, c3):
    bme = Componente.objects.create(nombre='BME280', categoria=c3.categoria)
    Material.objects.create(proyecto=riego, componente=c3, cantidad=2)  # Hay 3: alcanza
    Material.objects.create(proyecto=riego, componente=bme, cantidad=1)  # No hay
    assert [(f.componente.nombre, f.falta) for f in factibilidad(riego.materiales.all())] == [
        ('BME280', 1)
    ]


def test_falta_por_reservas_ajenas_y_dano(riego, c3):
    otro = Proyecto.objects.create(nombre='Otro')
    Material.objects.create(proyecto=otro, componente=c3, cantidad=3, situacion='asignado')
    Material.objects.create(proyecto=riego, componente=c3, cantidad=1)
    assert factibilidad(riego.materiales.all())[0].falta == 1
    # Abandonado, el otro ya no reserva: alcanza.
    otro.estado = EstadoProyecto.ABANDONADO
    otro.save()
    assert factibilidad(riego.materiales.all()) == []


def test_pestana(cliente_admin, riego, c3):
    bme = Componente.objects.create(nombre='BME280', categoria=c3.categoria)
    pedido = Pedido.objects.create(
        tienda=Tienda.objects.get(nombre='AliExpress'),
        fecha_compra=date(2026, 11, 1),
        moneda=Moneda.USD,
    )
    LineaPedido.objects.create(
        pedido=pedido,
        componente=bme,
        cantidad=1,
        precio_unitario=Decimal('3'),
        url_producto='https://ejemplo.cl/bme',
    )
    Material.objects.create(
        proyecto=riego, componente=c3, cantidad=1, situacion='asignado', rol='Cerebro'
    )
    Material.objects.create(proyecto=riego, componente=bme, cantidad=2, rol='Sensor')
    html = cliente_admin.get(url(riego)).content.decode()
    assert 'aria-current="page">Materiales</a>' in html
    assert 'Con lo disponible no alcanza' in html
    assert 'BME280</a>: 2' in html
    assert 'href="https://ejemplo.cl/bme"' in html  # FAC-3
    assert f'/por-comprar/anotar/{bme.pk}/' in html
    assert 'Cerebro' in html and 'Asignado (reservado)' in html


def test_pestana_se_puede_armar(cliente_admin, riego, c3):
    Material.objects.create(proyecto=riego, componente=c3, cantidad=1)
    assert 'Se puede armar' in cliente_admin.get(url(riego)).content.decode()


def test_pestana_en_consultas_acotadas(cliente_admin, riego, c3, django_assert_max_num_queries):
    for i in range(4):
        otro = Componente.objects.create(nombre=f'C{i}', categoria=c3.categoria)
        Material.objects.create(proyecto=riego, componente=otro, cantidad=1)
    with django_assert_max_num_queries(10):
        cliente_admin.get(url(riego))


def test_ficha_del_componente_dice_en_que_proyectos_se_usa(cliente_admin, riego, c3):
    Material.objects.create(
        proyecto=riego, componente=c3, cantidad=2, situacion='asignado', rol='Cerebro'
    )
    html = cliente_admin.get(c3.get_absolute_url()).content.decode()
    assert 'En proyectos' in html and f'href="{url(riego)}"' in html
    assert '1 disponible' in html and '2 reservados en proyectos' in html


def test_lista_del_inventario_muestra_lo_reservado(cliente_admin, riego, c3):
    Material.objects.create(proyecto=riego, componente=c3, cantidad=2, situacion='asignado')
    assert '2 reservados' in cliente_admin.get('/inventario/').content.decode()
