"""D-027: la base en un archivo SQLite, para consultarla fuera de Bodega.

Solo los datos: inventario, compras, proyectos, etiquetas y la información de los adjuntos (no
sus archivos). Sin usuarios ni contraseñas, sesiones, intentos de acceso ni auditoría.

Las tablas las crea Django con su editor de esquemas para SQLite: mismos nombres y columnas que
en Bodega. Los datos se copian valor por valor, sin pasar por save() ni bulk_create(): esos
reescribirían `creado` y `modificado` con la hora de la exportación.
"""

import logging
import sqlite3
import tempfile
from pathlib import Path

from django.apps import apps
from django.db import connection, connections, transaction
from django.db.backends.sqlite3.base import DatabaseWrapper
from django.utils import timezone

logger = logging.getLogger(__name__)

APPS_EXPORTADAS = ('core', 'inventario', 'archivos', 'compras', 'proyectos')
ALIAS = 'exportacion_sqlite'
POR_TANDA = 500


def modelos_exportados():
    """Los modelos con tabla de las apps exportadas, incluidas las tablas de los ManyToMany."""
    return [
        modelo
        for etiqueta in APPS_EXPORTADAS
        for modelo in apps.get_app_config(etiqueta).get_models(include_auto_created=True)
        if modelo._meta.managed and not modelo._meta.proxy
    ]


def exportar():
    """Devuelve los bytes del archivo SQLite. Se arma en un directorio temporal (en el
    contenedor, /tmp es tmpfs) que se borra siempre, también si algo falla."""
    with tempfile.TemporaryDirectory(prefix='bodega-sqlite-') as carpeta:
        ruta = Path(carpeta) / 'bodega.sqlite3'
        _crear(ruta)
        datos = ruta.read_bytes()
    _revisar(datos)
    return datos


def _crear(ruta):
    # Una conexión propia y suelta: no se registra en django.db.connections, así no cambia la
    # configuración que comparten las peticiones.
    destino = DatabaseWrapper(
        {**connections.settings['default'], 'NAME': str(ruta), 'CONN_MAX_AGE': 0}, alias=ALIAS
    )
    try:
        modelos = modelos_exportados()
        # atomic=False: el editor transaccional busca la conexión por su alias en `connections`.
        with destino.schema_editor(atomic=False) as editor:
            for modelo in modelos:
                if not modelo._meta.auto_created:  # Las de ManyToMany las crea su modelo
                    editor.create_model(modelo)
        # Una sola foto de la base: en PostgreSQL, una transacción de solo lectura que no ve los
        # cambios que lleguen mientras se copia. (En los tests ya hay una transacción abierta.)
        ya_en_transaccion = connection.in_atomic_block
        with transaction.atomic():
            if connection.vendor == 'postgresql' and not ya_en_transaccion:
                with connection.cursor() as cursor:
                    cursor.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY')
            with destino.constraint_checks_disabled():
                destino.set_autocommit(False)
                for modelo in modelos:
                    _copiar(modelo, destino)
                _anotar_exportacion(destino)
                destino.commit()
    finally:
        destino.close()


def _copiar(modelo, destino):
    campos = [f for f in modelo._meta.concrete_fields]
    tabla = destino.ops.quote_name(modelo._meta.db_table)
    columnas = ', '.join(destino.ops.quote_name(f.column) for f in campos)
    marcas = ', '.join(['%s'] * len(campos))
    # Tabla y columnas salen de los modelos (no del usuario) y van citadas; los valores van
    # como parámetros.
    sql = f'INSERT INTO {tabla} ({columnas}) VALUES ({marcas})'  # noqa: S608
    filas = modelo._base_manager.order_by('pk').values_list(*[f.attname for f in campos])
    with destino.cursor() as cursor:
        tanda = []
        for fila in filas.iterator(chunk_size=POR_TANDA):
            tanda.append(
                [
                    f.get_db_prep_save(v, connection=destino)
                    for f, v in zip(campos, fila, strict=True)
                ]
            )
            if len(tanda) == POR_TANDA:
                cursor.executemany(sql, tanda)
                tanda = []
        if tanda:
            cursor.executemany(sql, tanda)


def _anotar_exportacion(destino):
    with destino.cursor() as cursor:
        cursor.execute('CREATE TABLE bodega_exportacion (clave TEXT PRIMARY KEY, valor TEXT)')
        cursor.executemany(
            'INSERT INTO bodega_exportacion (clave, valor) VALUES (%s, %s)',
            [
                ('exportada', timezone.localtime().isoformat(timespec='seconds')),
                ('contenido', 'Solo datos (D-027): sin usuarios, sesiones, accesos ni auditoría'),
                ('adjuntos', 'Solo su información; los archivos quedan en Bodega'),
            ],
        )


def _revisar(datos):
    """Defensa en profundidad: el archivo no debe traer tablas de usuarios ni de sesiones."""
    with tempfile.NamedTemporaryFile(suffix='.sqlite3') as archivo:
        archivo.write(datos)
        archivo.flush()
        with sqlite3.connect(f'file:{archivo.name}?mode=ro', uri=True) as conexion:
            tablas = {
                t for (t,) in conexion.execute("SELECT name FROM sqlite_master WHERE type='table'")
            }
        conexion.close()
    prohibidas = [t for t in tablas if t.startswith(('auth_', 'django_', 'axes_', 'auditlog_'))]
    if prohibidas:
        raise RuntimeError(f'La exportación trae tablas que no debe: {prohibidas}')
