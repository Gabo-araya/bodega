"""Iteración 4, paso 6: descargar la base en SQLite (D-027)."""

import io
import sqlite3
from datetime import date
from decimal import Decimal

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from archivos.servicios import crear_adjunto
from compras.models import LineaPedido, Moneda, Pedido, Tienda
from core.exportar_sqlite import modelos_exportados
from core.models import Etiqueta
from inventario.models import Categoria, Componente, Existencia, Ubicacion
from proyectos.models import Material, Proyecto

pytestmark = pytest.mark.django_db


@pytest.fixture
def datos():
    caja = Ubicacion.objects.create(nombre='Caja 1')
    sensores = Categoria.objects.get(nombre='ESP32')
    c3 = Componente.objects.create(nombre='ESP32-C3 «ñandú»', categoria=sensores, cantidad_minima=2)
    Existencia.objects.create(componente=c3, ubicacion=caja, cantidad=4)
    riego = Proyecto.objects.create(nombre='Riego')
    riego.etiquetas.add(Etiqueta.objects.create(nombre='wifi'))
    Material.objects.create(proyecto=riego, componente=c3, cantidad=1, situacion='asignado')
    pedido = Pedido.objects.create(
        tienda=Tienda.objects.get(nombre='AliExpress'),
        fecha_compra=date(2026, 11, 1),
        moneda=Moneda.USD,
    )
    LineaPedido.objects.create(
        pedido=pedido, componente=c3, cantidad=3, precio_unitario=Decimal('2.35')
    )
    imagen = io.BytesIO()
    Image.new('RGB', (10, 10)).save(imagen, format='PNG')
    crear_adjunto(SimpleUploadedFile('f.png', imagen.getvalue()), proyecto=riego, titulo='Foto')
    return c3


def descargar(cliente, tmp_path):
    r = cliente.post('/descargar-base/')
    assert r.status_code == 200
    ruta = tmp_path / 'bodega.sqlite3'
    ruta.write_bytes(r.content)
    return r, sqlite3.connect(ruta)


def test_descarga(cliente_admin, datos, tmp_path):
    r, base = descargar(cliente_admin, tmp_path)
    assert r['Content-Type'] == 'application/vnd.sqlite3'
    assert r['Content-Disposition'].startswith('attachment; filename="bodega-')
    assert r['Cache-Control'] == 'no-store'
    assert r.content.startswith(b'SQLite format 3\x00')
    tablas = {t for (t,) in base.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {m._meta.db_table for m in modelos_exportados()} <= tablas
    assert 'proyectos_proyecto_etiquetas' in tablas and 'bodega_exportacion' in tablas


def test_sin_credenciales_ni_sesiones(cliente_admin, datos, tmp_path):
    _, base = descargar(cliente_admin, tmp_path)
    tablas = {t for (t,) in base.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert not [t for t in tablas if t.startswith(('auth_', 'django_', 'axes_', 'auditlog_'))]
    # Ni un hash de contraseña en ninguna parte del archivo.
    assert b'md5$' not in (tmp_path / 'bodega.sqlite3').read_bytes()


def test_datos_y_fechas_originales(cliente_admin, datos, tmp_path):
    _, base = descargar(cliente_admin, tmp_path)
    nombre, minimo, creado = base.execute(
        'SELECT nombre, cantidad_minima, creado FROM inventario_componente WHERE id = ?', [datos.pk]
    ).fetchone()
    assert (nombre, minimo) == ('ESP32-C3 «ñandú»', 2)
    assert creado.startswith(datos.creado.strftime('%Y-%m-%d %H:%M:%S'))  # No la hora de exportar
    assert base.execute('SELECT precio_unitario FROM compras_lineapedido').fetchone()[0] == 2.35
    assert base.execute(
        'SELECT e.nombre FROM proyectos_proyecto_etiquetas pe '
        'JOIN core_etiqueta e ON e.id = pe.etiqueta_id'
    ).fetchall() == [('wifi',)]
    assert base.execute('SELECT situacion FROM proyectos_material').fetchone() == ('asignado',)
    # Del adjunto, sus datos; el archivo no viaja.
    assert base.execute('SELECT titulo, forma FROM archivos_adjunto').fetchone() == (
        'Foto',
        'imagen',
    )
    assert base.execute('PRAGMA foreign_key_check').fetchall() == []


def test_solo_post(cliente_admin):
    assert cliente_admin.get('/descargar-base/').status_code == 405


def test_exige_sesion(client):
    assert client.post('/descargar-base/').status_code == 302


def test_exige_csrf(admin, client, datos):
    from django.test import Client

    cliente = Client(enforce_csrf_checks=True)
    cliente.force_login(admin)
    assert cliente.post('/descargar-base/').status_code == 403


def test_boton_en_config(cliente_admin):
    # Desde la iteración 11, en Config (D-052).
    html = cliente_admin.get('/config/').content.decode()
    assert 'action="/descargar-base/"' in html and 'Descargar la base (SQLite)' in html


def test_no_deja_archivos_ni_conexiones(cliente_admin, datos, tmp_path, monkeypatch):
    import tempfile

    from django.db import connections

    temporal = tmp_path / 'temporal'
    temporal.mkdir()
    monkeypatch.setattr(tempfile, 'tempdir', str(temporal))
    antes = set(connections.settings)
    descargar(cliente_admin, tmp_path)
    assert not list(temporal.iterdir())  # Ni la base ni la copia de la revisión
    assert set(connections.settings) == antes
