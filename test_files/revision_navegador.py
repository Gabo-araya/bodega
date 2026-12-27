"""Revisión en un navegador real: accesibilidad (axe-core), CSP, consola, tema y celular.

Uso (desde la raíz del proyecto, con el contenedor db arriba):
    venv/bin/python test_files/revision_navegador.py

Qué hace (metodología §7 y §10):
1. Recrea la base `bodega_pruebas` (nunca la real: se niega si el nombre no es ese), la migra y
   crea el usuario admin con una contraseña aleatoria que no se muestra.
2. Levanta Django en http://127.0.0.1:8002 con DEBUG=False, como en producción.
3. Recorre las páginas en Chromium en tres modos (tema claro, tema oscuro y celular de 390 px) y
   uno sin JavaScript. En cada página revisa:
   - axe-core, con las reglas de WCAG 2.2 A y AA y las buenas prácticas: 0 violaciones;
   - la consola: ningún error, incluidas las violaciones de la CSP;
   - que no haya desplazamiento horizontal.
4. Guarda capturas en test_files/capturas/ y un reporte en test_files/reportes/.

Sale con código 0 solo si no encontró ningún problema.
"""

import datetime
import functools
import http.server
import io
import json
import os
import secrets
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
os.environ['DJANGO_SETTINGS_MODULE'] = 'test_files.ajustes_revision'
os.environ['DJANGO_DEBUG'] = 'False'

import django  # noqa: E402

django.setup()

import psycopg  # noqa: E402
from django.conf import settings  # noqa: E402
from django.contrib.auth import get_user_model  # noqa: E402
from django.core.management import call_command  # noqa: E402
from django.db import connections  # noqa: E402
from playwright.sync_api import Error as PlaywrightError  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402
from psycopg import sql  # noqa: E402

from test_files.ajustes_revision import BASE_PRUEBAS  # noqa: E402

PUERTO = 8002
URL = f'http://127.0.0.1:{PUERTO}'
AXE = RAIZ / 'test_files' / 'vendor' / 'axe-core' / 'axe.min.js'
CAPTURAS = RAIZ / 'test_files' / 'capturas'
REPORTES = RAIZ / 'test_files' / 'reportes'
ETIQUETAS_AXE = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice']


@dataclass(frozen=True)
class Modo:
    nombre: str
    esquema: str  # prefers-color-scheme: lo usa el tema automático
    ancho: int
    alto: int
    celular: bool = False


MODOS = (
    Modo('claro', 'light', 1280, 900),
    Modo('oscuro', 'dark', 1280, 900),
    Modo('celular', 'light', 390, 844, celular=True),
)

PAGINAS_SIN_SESION = (('entrar', '/entrar/'), ('404-sin-sesion', '/no-existe/'))
PAGINAS_CON_SESION = (
    ('inicio', '/'),
    ('config', '/config/'),  # D-052
    # D-054: los árboles y las tiendas. La ubicación 1 (Estante A) tiene otras dentro.
    ('config-categorias', '/config/categorias/'),
    ('config-ordenar-ubicaciones', '/config/ubicaciones/'),
    ('config-tiendas', '/config/tiendas/'),
    # Iteración 14 (D-074): las etiquetas. La 1 es «bajo consumo» (la primera que se crea).
    # Iteración 15 (D-078): editar la ayuda.
    ('ayuda-nuevo-tema', '/ayuda/nuevo/'),
    ('ayuda-mis-notas', '/ayuda/inventario/notas/'),
    ('etiquetas', '/etiquetas/'),
    ('etiqueta', '/etiquetas/1/'),
    ('etiqueta-editar', '/etiquetas/1/editar/'),
    ('etiqueta-fusionar', '/etiquetas/1/fusionar/'),
    ('etiqueta-quitar', '/etiquetas/1/quitar/'),
    ('config-categoria-editar', '/config/categorias/1/'),
    ('ubicacion-nueva', '/inventario/ubicaciones/nueva/?padre=1'),
    ('ubicacion-no-se-quita', '/inventario/ubicaciones/1/quitar/'),
    # D-060: la caja (2) tiene una foto; subir otra.
    ('ubicacion-con-fotos', '/inventario/ubicaciones/2/'),
    ('ubicacion-subir', '/inventario/ubicaciones/2/adjuntos/nuevo/'),
    ('leer-markdown', '/archivos/5/leer/'),  # D-061
    # D-068: la ayuda, el mapa del sitio y la ayuda en el buscador.
    ('ayuda', '/ayuda/'),
    ('ayuda-tema', '/ayuda/fotos-y-documentos/'),
    ('mapa', '/mapa/'),
    # D-069: los agentes de IA.
    ('config-agentes', '/config/agentes/'),
    ('config-agentes-historial', '/config/agentes/historial/'),
    ('config-agente-revocar', '/config/agentes/1/revocar/'),
    ('buscar-en-la-ayuda', '/buscar/?q=estrella'),
    # D-063: la pestaña Ubicaciones del inventario, con y sin filtro.
    ('inventario-ubicaciones', '/inventario/ubicaciones/'),
    ('inventario-ubicaciones-filtradas', '/inventario/ubicaciones/?q=caja'),
    ('inventario', '/inventario/'),
    ('proyectos', '/proyectos/'),
    ('proyectos-falta-poco', '/proyectos/?armar=poco'),
    ('pedidos', '/pedidos/'),
    ('404', '/no-existe/'),
    ('inventario-pagina-2', '/inventario/?q=resistencia&pagina=2'),
    ('inventario-sin-resultados', '/inventario/?q=nada-parecido'),
    # La base se recrea en cada revisión: el ESP32-C3 es siempre el componente 1.
    ('ficha', '/inventario/1/'),
    ('ficha-minima', '/inventario/2/'),
    ('nuevo', '/inventario/nuevo/'),
    ('editar', '/inventario/1/editar/'),
    ('clonar', '/inventario/nuevo/?desde=1'),  # D-051: con su datasheet y su código
    ('ajustar', '/inventario/1/existencias/1/ajustar/'),
    ('equivalentes', '/inventario/1/equivalentes/'),  # CAT-8: el ESP32-C3 tiene un clon
    # DOC-8: el clon (32, creado al final) usa el datasheet del ESP32-C3 (adjunto 2).
    ('ficha-con-documento-de-otro', '/inventario/32/'),
    ('documentos-de-otros', '/inventario/32/documentos/'),
    ('quitar-documento-compartido', '/archivos/2/quitar/'),
    # Pedidos: 1 en USD con dos líneas y un comprobante; 2 en CLP en camino; 3 recibido.
    ('pedido-recibir', '/pedidos/1/recibir/'),
    # Por comprar: 1 = ESP32-C3, 2 = Resistencia 05 kΩ.
    ('por-comprar', '/por-comprar/'),
    ('por-comprar-anotar', '/por-comprar/anotar/1/'),
    ('pedido-armado', '/pedidos/nuevo/?por_comprar=1&por_comprar=2'),
    # Lista de compras: el riego (Resistencia 01 kΩ), un mínimo (Resistencia 02 kΩ) y lo anotado.
    ('lista-de-compras', '/por-comprar/lista/'),
    ('inventario-quedan-pocos', '/inventario/?stock=pocos'),
    # R1 (iteración 13): el encabezado de la ubicación, con sus padres, foto y las de adentro.
    ('inventario-en-una-ubicacion', '/inventario/?ubicacion=1'),
    ('pedido-recibido', '/pedidos/3/'),
    ('pedido', '/pedidos/1/'),
    ('pedido-nuevo', '/pedidos/nuevo/'),
    ('pedido-editar', '/pedidos/1/editar/'),
    ('pedidos-sin-resultados', '/pedidos/?estado=cancelado'),
    # Adjuntos del ESP32-C3: 1 foto, 2 PDF, 3 código.
    ('subir', '/inventario/1/adjuntos/nuevo/'),
    ('editar-adjunto', '/archivos/1/editar/'),
    ('quitar-adjunto', '/archivos/3/quitar/'),
    # Proyectos: 1 = Riego automático (completo, con portada), 2 = Estación (mínimo).
    ('proyecto', '/proyectos/1/'),
    ('proyecto-galeria', '/proyectos/1/galeria/'),  # DOC-7: con la foto de la bitácora
    ('proyecto-archivos', '/proyectos/1/archivos/'),
    ('proyecto-objetivos', '/proyectos/1/objetivos/'),
    ('proyecto-objetivos-editar', '/proyectos/1/objetivos/editar/'),
    ('proyecto-minimo-objetivos', '/proyectos/2/objetivos/'),
    # Materiales del riego: 1 = ESP32-C3 asignado, 2 = Resistencia 02 kΩ,
    # 3 = Resistencia 01 kΩ (sin existencias: falta).
    ('proyecto-materiales', '/proyectos/1/materiales/'),
    ('proyecto-materiales-editar', '/proyectos/1/materiales/editar/'),
    ('proyecto-instalar', '/proyectos/1/materiales/2/instalar/'),
    ('proyecto-instalar-sin-ubicacion', '/proyectos/1/materiales/3/instalar/'),
    ('proyecto-minimo-materiales', '/proyectos/2/materiales/'),
    # Bitácora del riego: 1 = error con síntoma, causa, solución y foto; 2 = avance; 3 = nota.
    ('proyecto-bitacora', '/proyectos/1/bitacora/'),
    ('proyecto-entrada', '/proyectos/1/bitacora/1/'),
    ('proyecto-entrada-sin-titulo', '/proyectos/1/bitacora/3/'),
    ('proyecto-entrada-diagrama', '/proyectos/1/bitacora/2/'),  # D-041: Mermaid
    ('proyecto-entrada-nueva', '/proyectos/1/bitacora/nueva/'),
    ('proyecto-entrada-editar', '/proyectos/1/bitacora/1/editar/'),
    ('proyecto-entrada-quitar', '/proyectos/1/bitacora/1/quitar/'),
    ('proyecto-entrada-adjunto', '/proyectos/1/bitacora/1/adjuntos/nuevo/'),
    ('proyecto-minimo-bitacora', '/proyectos/2/bitacora/'),
    ('proyecto-articulo', '/proyectos/1/articulo/'),
    ('proyecto-minimo-articulo', '/proyectos/2/articulo/'),
    ('bitacora', '/bitacora/'),
    ('bitacora-nueva', '/bitacora/nueva/'),  # D-086: elegir el proyecto
    ('buscar', '/buscar/'),
    ('buscar-esp32', '/buscar/?q=esp32'),
    ('buscar-sin-resultados', '/buscar/?q=zzzz'),
    ('bitacora-errores', '/bitacora/?tipo=error'),
    ('bitacora-sin-resultados', '/bitacora/?q=zzzz'),
    ('proyecto-minimo', '/proyectos/2/'),
    ('proyecto-minimo-archivos', '/proyectos/2/archivos/'),
    ('proyecto-minimo-galeria', '/proyectos/2/galeria/'),
    ('proyecto-con-equivalentes', '/proyectos/3/materiales/'),  # FAC-4
    ('proyecto-duplicar', '/proyectos/1/duplicar/'),  # PRY-10
    ('proyecto-relacionados', '/proyectos/1/relacionados/'),  # PRY-9: con el sensor
    ('proyecto-editar', '/proyectos/1/editar/'),
    ('proyecto-nuevo', '/proyectos/nuevo/'),
    ('proyectos-sin-resultados', '/proyectos/?estado=abandonado'),
)


# --- Preparación ---


def preparar_base():
    """Recrea bodega_pruebas desde cero. Se niega a tocar cualquier otra base."""
    datos = settings.DATABASES['default']
    if datos['NAME'] != BASE_PRUEBAS:
        sys.exit(f'Se niega a correr: la base es {datos["NAME"]!r}, no {BASE_PRUEBAS!r}.')
    connections.close_all()
    with psycopg.connect(
        host=datos['HOST'],
        port=datos['PORT'],
        user=datos['USER'],
        password=datos['PASSWORD'],
        dbname='postgres',
        autocommit=True,
    ) as conexion:
        nombre = sql.Identifier(BASE_PRUEBAS)
        conexion.execute(sql.SQL('DROP DATABASE IF EXISTS {} WITH (FORCE)').format(nombre))
        conexion.execute(sql.SQL('CREATE DATABASE {}').format(nombre))
    shutil.rmtree(settings.MEDIA_ROOT, ignore_errors=True)
    call_command('migrate', verbosity=0)
    clave = secrets.token_urlsafe(24)
    admin = get_user_model().objects.create_superuser('admin', password=clave)
    cargar_inventario_de_prueba()
    cargar_agentes_de_prueba(admin)
    connections.close_all()
    return clave


def cargar_agentes_de_prueba(admin):
    """D-069: un token activo, uno revocado y algunas acciones, para Config › Agentes."""
    from agentes.models import AccionAgente, Permiso, TokenAgente

    activo, _ = TokenAgente.crear('Claude Code en el M720q', Permiso.LECTURA, admin)
    revocado, _ = TokenAgente.crear('Notebook (perdido)', Permiso.LECTURA, admin)
    revocado.revocar()
    for herramienta, parametros, estado, resultado in (
        ('buscar', {'q': 'esp32'}, 200, '4 resultados'),
        ('componente', {'id': 1}, 200, 'ESP32-C3 SuperMini'),
        ('buscar', {'q': 'rele'}, 401, 'Token inválido o revocado'),
    ):
        AccionAgente.objects.create(
            token=activo if estado < 400 else None,
            herramienta=herramienta,
            metodo='GET',
            ruta=f'/api/v1/{herramienta}/',
            parametros=parametros,
            estado=estado,
            resultado=resultado,
            ip='127.0.0.1',
            duracion_ms=12,
        )


def cargar_inventario_de_prueba():
    """Componentes suficientes para ver la lista con ubicaciones, estados y dos páginas."""
    from inventario.models import Categoria, Componente, EstadoExistencia, Existencia, Ubicacion

    estante = Ubicacion.objects.create(nombre='Estante A')
    caja = Ubicacion.objects.create(nombre='Caja de microcontroladores', padre=estante)
    cajon = Ubicacion.objects.create(nombre='Cajón 3', padre=caja)
    c3 = Componente.objects.create(
        nombre='ESP32-C3 SuperMini',
        modelo='ESP32-C3',
        resumen='Microcontrolador RISC-V con WiFi y Bluetooth LE',
        fabricante='Espressif',
        explicacion=(
            '# Alimentación\n\nAcepta **5 V** por USB-C o *3,3 V* por el pin `3V3`.\n\n'
            '- No conectar ambos a la vez.\n- El LED azul está en el GPIO 8.\n\n'
            '| Pin | Uso |\n|---|---|\n| GPIO 8 | LED |\n| GPIO 9 | BOOT |\n\n'
            '```\nvoid setup() { pinMode(8, OUTPUT); }\n```\n\n'
            '[Guía de Espressif](https://ejemplo.cl/guia)'
        ),
        notas='Con antena cerámica el alcance es corto.',
        categoria=Categoria.objects.get(nombre='ESP32'),
    )
    c3.especificaciones.create(nombre='Voltaje de operación', valor='3,3', unidad='V')
    c3.especificaciones.create(nombre='Flash', valor='4', unidad='MB')
    c3.enlaces.create(titulo='Datasheet', url='https://ejemplo.cl/esp32-c3.pdf')
    # CAT-4: etiquetas compartidas con los proyectos (D-038).
    from core.models import Etiqueta

    for nombre in ('wifi', 'bajo consumo'):
        c3.etiquetas.add(Etiqueta.objects.get_or_create(nombre=nombre)[0])
    Existencia.objects.create(componente=c3, ubicacion=cajon, cantidad=3)
    cargar_adjuntos_de_prueba(c3)
    danado = Existencia.objects.create(
        componente=c3, ubicacion=caja, estado=EstadoExistencia.DANADO, cantidad=2
    )
    # INV-5: un ajuste a mano, para verlo en la ficha (queda 1 dañado, como antes).
    from inventario.models import MotivoAjuste
    from inventario.servicios import ajustar

    ajustar(danado.pk, -1, MotivoAjuste.ROTO, 'Se quemó el regulador al soldarlo')
    resistencias = Categoria.objects.get(nombre='Resistencias')
    for i in range(30):
        r = Componente.objects.create(nombre=f'Resistencia {i + 1:02} kΩ', categoria=resistencias)
        if i % 3:
            Existencia.objects.create(componente=r, ubicacion=caja, cantidad=10)
    cargar_pedidos_de_prueba(c3)
    cargar_proyectos_de_prueba()


def cargar_pedidos_de_prueba(c3):
    from datetime import date
    from decimal import Decimal

    from django.core.files.uploadedfile import SimpleUploadedFile

    from archivos.servicios import crear_adjunto
    from compras.models import EstadoPedido, LineaPedido, Moneda, Pedido, PorComprar, Tienda
    from compras.servicios import Recepcion, recibir
    from inventario.models import Componente, Ubicacion

    usd = Pedido.objects.create(
        tienda=Tienda.objects.get(nombre='AliExpress'),
        vendedor='Teyleten Robot Store',
        numero_orden='8191234567890123',
        fecha_compra=date(2026, 11, 2),
        moneda=Moneda.USD,
        envio=Decimal('1.99'),
        impuestos=Decimal('0.53'),
        total_clp=9870,
        nota='Llegó en 18 días.',
    )
    LineaPedido.objects.create(
        pedido=usd,
        componente=c3,
        cantidad=3,
        precio_unitario=Decimal('2.35'),
        variante='Con pines soldados',
        url_producto='https://ejemplo.cl/item/esp32c3',
    )
    LineaPedido.objects.create(
        pedido=usd,
        componente=Componente.objects.get(nombre='Resistencia 01 kΩ'),
        cantidad=100,
        precio_unitario=Decimal('0.01'),
    )
    clp = Pedido.objects.create(
        tienda=Tienda.objects.get(nombre='Mercado Libre'),
        fecha_compra=date(2026, 12, 1),
        estado=EstadoPedido.EN_CAMINO,
        moneda=Moneda.CLP,
        envio=Decimal('2990'),
    )
    LineaPedido.objects.create(
        pedido=clp,
        componente=Componente.objects.get(nombre='Resistencia 02 kΩ'),
        cantidad=50,
        precio_unitario=Decimal('20'),
    )
    recibido = Pedido.objects.create(
        tienda=Tienda.objects.get(nombre='Amazon'),
        fecha_compra=date(2026, 10, 15),
        moneda=Moneda.USD,
    )
    linea = LineaPedido.objects.create(
        pedido=recibido, componente=c3, cantidad=2, precio_unitario=Decimal('6.99')
    )
    recibir(
        recibido, date(2026, 10, 30), [Recepcion(linea, 1, Ubicacion.objects.get(nombre='Cajón 3'))]
    )
    PorComprar.objects.create(componente=c3, cantidad=5, nota='Para el riego automático')
    PorComprar.objects.create(componente=Componente.objects.get(nombre='Resistencia 05 kΩ'))
    crear_adjunto(
        SimpleUploadedFile('boleta.pdf', b'%PDF-1.4\n%%EOF'),
        pedido=usd,
        titulo='Comprobante de AliExpress',
        tipo='comprobante',
    )


def cargar_proyectos_de_prueba():
    from datetime import timedelta

    from django.core.files.uploadedfile import SimpleUploadedFile
    from django.utils import timezone

    from archivos.servicios import crear_adjunto
    from core.models import Etiqueta
    from inventario.models import Componente
    from proyectos.models import (
        EntradaBitacora,
        EstadoProyecto,
        Material,
        Objetivo,
        Proyecto,
        Tarea,
    )

    riego = Proyecto.objects.create(
        nombre='Riego automático',
        resumen='Riega el huerto cuando la tierra está seca',
        descripcion=(
            '### Idea\n\nUn **ESP32-C3** lee un sensor de humedad capacitivo y abre una '
            'válvula de 12 V con un relé.\n\n- Bajo consumo: *deep sleep* entre lecturas\n'
            '- Avisos por WiFi'
        ),
        repositorio='https://github.com/ejemplo/riego-automatico',
    )
    riego.etiquetas.add(
        Etiqueta.objects.create(nombre='riego'), Etiqueta.objects.get(nombre='wifi')
    )
    riego.estado = EstadoProyecto.EN_CURSO
    riego.save()
    portada = crear_adjunto(
        SimpleUploadedFile('riego.png', imagen_de_prueba()),
        proyecto=riego,
        titulo='Prototipo en la protoboard',
        texto_alternativo='Placa azul con el chip al centro, montada para el riego',
        publicable=True,
    )
    crear_adjunto(
        SimpleUploadedFile('riego.ino', b'void loop() { leerHumedad(); }'),
        proyecto=riego,
        titulo='Programa principal',
        tipo='codigo',
    )
    riego.portada = portada
    riego.save()
    medir = Objetivo.objects.create(proyecto=riego, texto='Medir la humedad de la tierra', orden=0)
    Objetivo.objects.create(
        proyecto=riego,
        texto='Regar sin intervención',
        estado='cumplido',
        nota_resultado='Una válvula de 12 V con un relé; el ESP32 la abre 30 s.',
        orden=1,
    )
    Objetivo.objects.create(
        proyecto=riego, texto='Alimentación solar', estado='descartado', orden=2
    )
    Tarea.objects.create(
        proyecto=riego, objetivo=medir, titulo='Calibrar el sensor capacitivo', estado='hecha'
    )
    Tarea.objects.create(
        proyecto=riego,
        objetivo=medir,
        titulo='Probar una semana en la maceta',
        detalle='Anotar las lecturas a las 8:00 y a las 20:00.',
        estado='en_curso',
    )
    Tarea.objects.create(proyecto=riego, titulo='Dibujar el esquema en KiCad')
    Material.objects.create(
        proyecto=riego,
        componente=Componente.objects.get(nombre='ESP32-C3 SuperMini'),
        cantidad=1,
        situacion='asignado',
        rol='Cerebro: lee el sensor y abre la válvula',
    )
    Material.objects.create(
        proyecto=riego,
        componente=Componente.objects.get(nombre='Resistencia 02 kΩ'),
        cantidad=2,
        rol='Divisor de tensión',
    )
    Componente.objects.filter(nombre='Resistencia 02 kΩ').update(cantidad_minima=15)
    Material.objects.create(
        proyecto=riego,
        componente=Componente.objects.get(nombre='Resistencia 01 kΩ'),
        cantidad=4,
        rol='Pull-up',
    )
    ahora = timezone.now()
    error = EntradaBitacora.objects.create(
        proyecto=riego,
        fecha=ahora - timedelta(days=3),
        tipo='error',
        titulo='El ESP32 se reinicia al activar la bomba',
        texto=(
            '## Qué pasó\n\nAl encender la bomba, la placa se reinicia.\n\n'
            '```arduino\n#define BOMBA 5\n\nvoid loop() {\n'
            '  int humedad = analogRead(A0);  // 0 a 4095\n'
            '  if (humedad > 2800) {\n'
            '    Serial.println("Regando");\n'
            '    digitalWrite(BOMBA, HIGH);\n  }\n}\n```'
        ),
        sintoma='Reinicio con «Brownout detector was triggered»',
        causa='La bomba hace caer la tensión de la fuente compartida',
        solucion='Fuente aparte para la bomba y un condensador de 470 µF',
        publicable=True,
    )
    # BIT-4: la entrada cita el componente, un objetivo y una tarea.
    error.componentes.add(Componente.objects.get(nombre='ESP32-C3 SuperMini'))
    error.objetivos.add(medir)
    error.tareas.add(Tarea.objects.get(titulo='Probar una semana en la maceta'))
    crear_adjunto(
        SimpleUploadedFile('osciloscopio.png', imagen_de_prueba(640, 480)),
        entrada=error,
        titulo='Caída de tensión',
        texto_alternativo='Osciloscopio con la tensión cayendo a 2,6 V al encender la bomba',
        publicable=True,
    )
    EntradaBitacora.objects.create(
        proyecto=riego,
        fecha=ahora - timedelta(days=1),
        tipo='avance',
        titulo='Primer riego automático',
        texto=(
            'Regó **20 segundos** cuando la humedad bajó del 35 %.\n\n'
            '```mermaid\nflowchart LR\n  accTitle: Ciclo de riego\n'
            '  S[Sensor de humedad] --> E{¿Bajo 35 %?}\n'
            '  E -- Sí --> V[Abrir la válvula 20 s]\n  E -- No --> D[Dormir 10 min]\n'
            '  V --> D\n  D --> S\n```'
        ),
        publicable=True,
    )
    EntradaBitacora.objects.create(
        proyecto=riego, tipo='nota', texto='Comprar manguera de 4 mm para el goteo'
    )
    Proyecto.objects.create(nombre='Estación meteorológica')
    # CAT-8: al final, para no cambiar los números de las páginas de arriba.
    from inventario.models import Equivalencia, Existencia, Ubicacion

    clon = Componente.objects.create(
        nombre='Placa C3 SuperMini genérica',  # Sin «esp32»: la búsqueda HTMX espera uno
        categoria=Componente.objects.get(nombre='ESP32-C3 SuperMini').categoria,
    )
    a, b = sorted((clon.pk, Componente.objects.get(nombre='ESP32-C3 SuperMini').pk))
    Equivalencia.objects.create(componente_a_id=a, componente_b_id=b, nota='Mismo pinout')
    # DOC-8: el clon usa el datasheet del original.
    hoja = Componente.objects.get(nombre='ESP32-C3 SuperMini').adjuntos.get(tipo='datasheet')
    clon.documentos_compartidos.add(hoja)
    # FAC-4: un proyecto que se puede armar contando el clon.
    Existencia.objects.create(
        componente=clon, ubicacion=Ubicacion.objects.get(nombre='Cajón 3'), cantidad=3
    )
    esp32 = Componente.objects.con_cantidades().get(nombre='ESP32-C3 SuperMini')
    sensor = Proyecto.objects.create(nombre='Sensor de humedad portátil')
    # PRY-9: relacionado con el riego.
    from proyectos.models import Relacion

    Relacion.objects.create(
        proyecto_a=Proyecto.objects.get(nombre='Riego automático'),
        proyecto_b=sensor,
        nota='Usa su sensor de humedad',
    )
    Material.objects.create(
        proyecto=sensor, componente=esp32, cantidad=max(esp32.disponible, 0) + 2, rol='Cerebro'
    )
    # BLG-5: el riego ya se publicó; la estación, no.
    Proyecto.objects.filter(nombre='Riego automático').update(
        url_publicacion='https://blog.ejemplo.cl/riego-automatico',
        fecha_publicacion=datetime.date(2026, 11, 30),
    )


def imagen_de_prueba(ancho=800, alto=600):
    """Una "placa" azul con pines: bytes PNG."""
    from PIL import Image, ImageDraw

    imagen = Image.new('RGB', (ancho, alto), '#1d3f8f')
    dibujo = ImageDraw.Draw(imagen)
    for x in range(60, ancho - 40, 60):
        dibujo.ellipse((x - 12, 30, x + 12, 54), fill='#d4af37')
        dibujo.ellipse((x - 12, alto - 54, x + 12, alto - 30), fill='#d4af37')
    dibujo.rectangle((ancho // 3, alto // 3, ancho * 2 // 3, alto * 2 // 3), fill='#222')
    datos = io.BytesIO()
    imagen.save(datos, format='PNG')
    return datos.getvalue()


def cargar_adjuntos_de_prueba(componente):
    from django.core.files.uploadedfile import SimpleUploadedFile

    from archivos.servicios import crear_adjunto
    from inventario.models import Ubicacion

    if settings.MEDIA_ROOT == settings.BASE_DIR / 'data' / 'media':
        sys.exit('Se niega a correr: los adjuntos de prueba irían a data/media.')
    crear_adjunto(
        SimpleUploadedFile('placa.png', imagen_de_prueba()),
        componente=componente,
        titulo='Vista superior',
        texto_alternativo='Placa azul con dos filas de pines dorados y el chip al centro',
        publicable=True,
    )
    crear_adjunto(
        SimpleUploadedFile('ds.pdf', b'%PDF-1.4\n%%EOF'),
        componente=componente,
        titulo='Datasheet ESP32-C3',
        tipo='datasheet',
    )
    crear_adjunto(
        SimpleUploadedFile('blink.ino', b'void setup() { pinMode(8, OUTPUT); }'),
        componente=componente,
        titulo='Blink en el GPIO 8',
        tipo='codigo',
    )
    # D-060: una foto de la ubicación donde está (la caja), para la ficha y su página.
    crear_adjunto(
        SimpleUploadedFile('caja.png', imagen_de_prueba(600, 400)),
        ubicacion=Ubicacion.objects.get(nombre='Caja de microcontroladores'),
        titulo='Caja abierta',
        texto_alternativo='Caja plástica con separadores y placas en cada uno',
    )
    # D-061: un Markdown, para leerlo formateado (con código y un diagrama). Es el adjunto 5.
    crear_adjunto(
        SimpleUploadedFile(
            'montaje.md',
            (
                '# Montaje\n\nAlimentar con **3,3 V**; nunca 5 V en los GPIO.\n\n'
                '## Pasos\n\n1. Soldar los pines.\n2. Probar el LED.\n\n'
                '```python\nfrom machine import Pin\nPin(8, Pin.OUT).on()\n```\n\n'
                '```mermaid\ngraph LR; USB-->Regulador-->ESP32\n```\n'
            ).encode(),
        ),
        componente=componente,
        titulo='Notas de montaje',
        tipo='otro',
    )


def levantar_servidor():
    servidor = subprocess.Popen(  # noqa: S603
        [
            sys.executable,
            'manage.py',
            'runserver',
            f'127.0.0.1:{PUERTO}',
            '--insecure',
            '--noreload',
        ],
        cwd=RAIZ,
        env={**os.environ, 'PYTHONPATH': str(RAIZ)},
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    for _ in range(50):
        try:
            with urllib.request.urlopen(f'{URL}/salud/', timeout=2):  # noqa: S310
                return servidor
        except (urllib.error.URLError, ConnectionError):
            time.sleep(0.2)
    servidor.terminate()
    sys.exit('El servidor de revisión no respondió en /salud/.')


# --- Revisión de una página ---


class Revisor:
    def __init__(self, axe):
        self.axe = axe
        self.problemas = []
        self.revisadas = 0

    def anotar(self, modo, pagina, tipo, detalle):
        self.problemas.append({'modo': modo, 'pagina': pagina, 'tipo': tipo, 'detalle': detalle})

    def revisar(self, page, modo, nombre, errores_consola):
        self.revisadas += 1
        # D-041: los diagramas Mermaid se dibujan en un marco aparte; se esperan antes de revisar
        # (las imágenes de abajo incluyen el SVG). Uno que no se dibuja es un problema. El
        # artículo exportado no tiene JavaScript: ahí queda como código, para el blog.
        sin_dibujar = (
            "!!document.body && document.body.hasAttribute('data-marco-diagramas') && "
            "document.querySelectorAll('pre.diagrama:not(figure pre)').length"
        )
        if page.evaluate(sin_dibujar) and not esperar(page, f'!({sin_dibujar})', 15):
            self.anotar(modo, nombre, 'diagrama', 'Mermaid no dibujó el diagrama')
        # Las imágenes diferidas (loading="lazy") se cargan antes de la captura; una que no
        # carga es un problema, no un recuadro vacío que pasa inadvertido.
        rotas = page.evaluate(
            """async () => {
                const imagenes = [...document.images];
                imagenes.forEach(i => { i.loading = 'eager'; });
                await Promise.all(imagenes.map(i => i.decode().catch(() => null)));
                return imagenes.filter(i => !i.naturalWidth).map(i => i.getAttribute('src'));
            }"""
        )
        if rotas:
            self.anotar(modo, nombre, 'imagen-rota', rotas)
        page.screenshot(path=CAPTURAS / f'{modo}-{nombre}.png', full_page=True)

        # Runtime.evaluate no pasa por la CSP: axe se inyecta sin abrirle la puerta a nadie.
        page.evaluate(self.axe)
        resultado = page.evaluate(
            'etiquetas => axe.run(document, {runOnly: {type: "tag", values: etiquetas}})',
            ETIQUETAS_AXE,
        )
        for violacion in resultado['violations']:
            self.anotar(
                modo,
                nombre,
                'axe',
                {
                    'regla': violacion['id'],
                    'impacto': violacion['impact'],
                    'ayuda': violacion['help'],
                    'elementos': [n['target'] for n in violacion['nodes']],
                },
            )

        if page.evaluate(
            'document.documentElement.scrollWidth > document.documentElement.clientWidth'
        ):
            self.anotar(modo, nombre, 'desplazamiento horizontal', page.url)

        for error in errores_consola:
            self.anotar(modo, nombre, 'consola', error)
        errores_consola.clear()


def abrir_contexto(navegador, modo, javascript=True):
    contexto = navegador.new_context(
        color_scheme=modo.esquema,
        viewport={'width': modo.ancho, 'height': modo.alto},
        is_mobile=modo.celular,
        has_touch=modo.celular,
        java_script_enabled=javascript,
        locale='es-CL',
    )
    page = contexto.new_page()
    errores = []

    def en_consola(mensaje):
        # Chrome anota como error el estado de la página misma (404, 429): en las páginas de
        # error es lo esperado. Los recursos que fallan se revisan aparte, en en_respuesta.
        if mensaje.type == 'error' and not mensaje.text.startswith('Failed to load resource'):
            errores.append(mensaje.text)

    def en_respuesta(respuesta):
        if respuesta.status >= 400 and respuesta.request.resource_type != 'document':
            errores.append(f'{respuesta.status} al cargar {respuesta.url}')

    page.on('console', en_consola)
    page.on('response', en_respuesta)
    page.on('pageerror', lambda e: errores.append(str(e)))
    return contexto, page, errores


def enviar(page, selector):
    """Envía un formulario y espera la página de respuesta: leerla justo después del clic a veces
    daba todavía la anterior."""
    with page.expect_navigation():
        page.click(selector)


def entrar(page, usuario, clave):
    page.goto(f'{URL}/entrar/')
    page.fill('#id_username', usuario)
    page.fill('#id_password', clave)
    page.click('button[type=submit]')


def revisar_modo(navegador, revisor, modo, clave):
    contexto, page, errores = abrir_contexto(navegador, modo)
    m = modo.nombre

    for nombre, ruta in PAGINAS_SIN_SESION:
        page.goto(URL + ruta)
        revisor.revisar(page, m, nombre, errores)

    entrar(page, 'admin', 'clave-equivocada')
    revisor.revisar(page, m, 'entrar-con-error', errores)

    # Bloqueo de axes con otro usuario, para no bloquear a admin.
    for _ in range(6):
        entrar(page, f'intruso-{m}', 'clave-equivocada')
    if 'Acceso bloqueado' not in page.content():
        revisor.anotar(m, 'bloqueado', 'funcional', 'axes no mostró la página de bloqueo')
    revisor.revisar(page, m, 'bloqueado', errores)

    entrar(page, 'admin', clave)
    if page.url != f'{URL}/':
        revisor.anotar(m, 'entrar', 'funcional', f'el login no llevó al inicio: {page.url}')
    for nombre, ruta in PAGINAS_CON_SESION:
        page.goto(URL + ruta)
        revisor.revisar(page, m, nombre, errores)

    # D-035: en el celular, el menú plegado se abre con un toque y lleva a la sección.
    if modo.celular:
        page.goto(f'{URL}/inventario/')
        menu = page.locator('details.menu-movil')
        if menu.locator('nav').is_visible():
            revisor.anotar(m, 'menu-movil', 'funcional', 'el menú no parte plegado')
        menu.locator('summary').click()
        revisor.revisar(page, m, 'menu-movil-abierto', errores)
        menu.get_by_role('link', name='Bitácora').click()
        page.wait_for_url(f'{URL}/bitacora/')
    elif page.locator('details.menu-movil').is_visible():
        revisor.anotar(m, 'menu-movil', 'funcional', 'el menú plegable aparece en pantalla ancha')

    # Formulario enviado vacío: resumen de errores y errores junto a cada campo.
    page.goto(f'{URL}/inventario/nuevo/')
    enviar(page, 'button:has-text("Guardar y seguir editando")')
    if 'Hay errores en el formulario' not in page.content():
        revisor.anotar(m, 'nuevo-con-errores', 'funcional', 'no aparece el resumen de errores')
    revisor.revisar(page, m, 'nuevo-con-errores', errores)

    # Ajuste con «Otro» y sin nota: el error queda junto a la nota (INV-5).
    page.goto(f'{URL}/inventario/1/existencias/1/ajustar/')
    page.select_option('#id_motivo', 'otro')
    page.fill('#id_cantidad', '1')
    enviar(page, 'button:has-text("Ajustar")')
    if 'cuente qué pasó' not in page.content():
        revisor.anotar(m, 'ajustar-con-errores', 'funcional', 'no aparece el error de la nota')
    revisor.revisar(page, m, 'ajustar-con-errores', errores)

    # Duplicar con un nombre que ya existe (PRY-10).
    page.goto(f'{URL}/proyectos/1/duplicar/')
    page.fill('#id_nombre', 'Estación meteorológica')
    enviar(page, 'button:has-text("Duplicar")')
    if 'Ya hay un proyecto con ese nombre' not in page.content():
        revisor.anotar(m, 'duplicar-con-errores', 'funcional', 'no aparece el error del nombre')
    revisor.revisar(page, m, 'duplicar-con-errores', errores)

    # Equivalente sin elegir (CAT-8).
    page.goto(f'{URL}/inventario/1/equivalentes/')
    enviar(page, 'button:has-text("Marcar como equivalente")')
    if 'Hay errores en el formulario' not in page.content():
        revisor.anotar(m, 'equivalentes-con-errores', 'funcional', 'no aparece el resumen')
    revisor.revisar(page, m, 'equivalentes-con-errores', errores)

    # Documento de otro componente sin elegir (DOC-8).
    page.goto(f'{URL}/inventario/32/documentos/')
    enviar(page, 'button:has-text("Usar este archivo")')
    if 'Hay errores en el formulario' not in page.content():
        revisor.anotar(m, 'documentos-con-errores', 'funcional', 'no aparece el resumen')
    revisor.revisar(page, m, 'documentos-con-errores', errores)

    # Soltar un archivo en la página de subida: llega al campo y llena el título (paso 2 de la
    # iteración 10). Se simula el arrastre con un DataTransfer del propio navegador.
    page.goto(f'{URL}/inventario/1/adjuntos/nuevo/')
    page.evaluate(
        """() => {
            const datos = new DataTransfer();
            datos.items.add(new File(['%PDF-1.4'], 'hoja-de-datos.pdf', {type: 'application/pdf'}));
            for (const tipo of ['dragenter', 'dragover', 'drop']) {
                document.body.dispatchEvent(
                    new DragEvent(tipo, {dataTransfer: datos, bubbles: true, cancelable: true}));
            }
        }"""
    )
    soltado = page.evaluate(
        """() => [document.getElementById('id_archivo').files.length,
                  document.getElementById('id_titulo').value,
                  document.querySelector('[role=status]').textContent,
                  document.getElementById('id_texto_alternativo').value]"""
    )
    # D-064: el texto alternativo también toma el título.
    esperado = [1, 'hoja-de-datos', 'Archivo listo: hoja-de-datos.pdf.', 'hoja-de-datos']
    if soltado != esperado:
        revisor.anotar(m, 'subir-soltado', 'funcional', f'al soltar un archivo: {soltado}')
    revisor.revisar(page, m, 'subir-soltado', errores)

    # Iteración 14: soltar algo que no es un archivo (una imagen de otra página) avisa y no sale.
    page.goto(f'{URL}/inventario/1/adjuntos/nuevo/')
    page.evaluate(
        """() => {
            const datos = new DataTransfer();
            datos.setData('text/uri-list', 'https://ejemplo.cl/foto.jpg');
            for (const tipo of ['dragenter', 'dragover', 'drop']) {
                document.body.dispatchEvent(
                    new DragEvent(tipo, {dataTransfer: datos, bubbles: true, cancelable: true}));
            }
        }"""
    )
    aviso = page.locator('[role=status]').inner_text()
    if 'no es un archivo del equipo' not in aviso or '/adjuntos/nuevo/' not in page.url:
        revisor.anotar(m, 'subir-no-archivo', 'funcional', f'al soltar un enlace: {aviso}')

    # Iteración 14 (lo que le pasó al usuario): subir una imagen y después otra al mismo
    # componente; las dos quedan.
    antes = page.goto(f'{URL}/inventario/1/').text().count('class="adjunto-miniatura')
    for nombre in ('primera', 'segunda'):
        page.goto(f'{URL}/inventario/1/adjuntos/nuevo/')
        page.set_input_files(
            '#id_archivo',
            files=[
                {'name': f'{nombre}.png', 'mimeType': 'image/png', 'buffer': imagen_de_prueba(300)}
            ],
        )
        page.locator('button:has-text("Guardar")').first.click()
        page.wait_for_load_state()
    despues = page.content().count('class="adjunto-miniatura')
    if despues != antes + 2 or 'Foto de primera' in page.content():
        revisor.anotar(m, 'subir-dos', 'funcional', f'miniaturas: {antes} → {despues}')

    # D-064: escribir el título lo copia al texto alternativo; uno escrito a mano se respeta.
    page.goto(f'{URL}/inventario/1/adjuntos/nuevo/')
    page.fill('#id_titulo', 'Vista inferior')
    copiado = page.input_value('#id_texto_alternativo')
    page.fill('#id_texto_alternativo', 'Placa por debajo, con las soldaduras')
    page.fill('#id_titulo', 'Otra cosa')
    respetado = page.input_value('#id_texto_alternativo')
    if [copiado, respetado] != ['Vista inferior', 'Placa por debajo, con las soldaduras']:
        revisor.anotar(m, 'subir-alternativo', 'funcional', f'{copiado!r}, {respetado!r}')

    # P9: una miniatura abre el visor con la imagen; Esc lo cierra y el foco vuelve al enlace.
    page.goto(f'{URL}/inventario/1/')
    enlace = page.locator('#adjuntos a[data-visor]').first
    enlace.focus()
    page.keyboard.press('Enter')
    # Sin wait_for_function: la CSP (sin 'unsafe-eval') no deja evaluar texto.
    page.wait_for_selector('#visor-imagen[open]')
    page.locator('.visor-foto').evaluate('(foto) => foto.decode()')  # Ya cargada
    abierto = page.evaluate(
        """() => [document.querySelector('#visor-titulo').textContent,
                  document.querySelector('.visor-foto').alt !== '',
                  document.querySelector('[data-visor-abrir]').getAttribute('href')]"""
    )
    revisor.revisar(page, m, 'visor-abierto', errores)
    page.keyboard.press('Escape')
    cerrado = page.evaluate(
        "() => [document.getElementById('visor-imagen').open, document.activeElement.dataset.visor]"
    )
    if not (abierto[0] and abierto[1] and abierto[2].startswith('/archivos/')) or cerrado[0]:
        revisor.anotar(m, 'visor', 'funcional', f'{abierto}, {cerrado}')
    if cerrado[1] != abierto[0]:
        revisor.anotar(m, 'visor', 'funcional', f'el foco no vuelve al enlace: {cerrado}')

    # D-067: la estrella marca la foto principal y, otra vez, la quita (queda como estaba).
    page.goto(f'{URL}/inventario/1/')
    estrella = '#adjuntos .estrella'
    page.locator(estrella).first.click()
    page.wait_for_load_state()
    marcada = page.locator(estrella).first.get_attribute('aria-pressed')
    revisor.revisar(page, m, 'estrella-marcada', errores)
    page.locator(estrella).first.click()
    page.wait_for_load_state()
    if [marcada, page.locator(estrella).first.get_attribute('aria-pressed')] != ['true', 'false']:
        revisor.anotar(m, 'estrella', 'funcional', f'marcada: {marcada}')

    # Iteración 13: la misma estrella dentro del visor, antes de «Abrir más grande».
    page.goto(f'{URL}/inventario/1/')
    enlace = page.locator('#adjuntos a[data-visor-estrella]').first
    id_formulario = enlace.get_attribute('data-visor-estrella')
    enlace.click()
    page.wait_for_selector('#visor-imagen[open] button[data-visor-estrella]:not([hidden])')
    en_visor = page.locator('#visor-imagen button[data-visor-estrella]')
    antes = [en_visor.get_attribute('aria-pressed'), en_visor.get_attribute('form')]
    orden = page.evaluate(
        """() => {
            const b = document.querySelector('#visor-imagen button[data-visor-estrella]');
            const a = document.querySelector('[data-visor-abrir]');
            return Boolean(b.compareDocumentPosition(a) & Node.DOCUMENT_POSITION_FOLLOWING);
        }"""
    )
    revisor.revisar(page, m, 'visor-con-estrella', errores)
    en_visor.click()
    page.wait_for_load_state()
    pagina = f'#{id_formulario} button'
    marcada = page.locator(pagina).get_attribute('aria-pressed')
    page.locator(pagina).click()  # La deja como estaba
    page.wait_for_load_state()
    if antes != ['false', id_formulario] or not orden or marcada != 'true':
        revisor.anotar(m, 'visor-estrella', 'funcional', f'{antes}, {orden}, {marcada}')

    # D-069: crear un token muestra su secreto una vez.
    page.goto(f'{URL}/config/agentes/')
    page.fill('#id_nombre', f'Prueba {m}')
    page.click('button:has-text("Crear token")')
    page.wait_for_load_state()
    secreto = page.input_value('#token-secreto')
    if not secreto.startswith('bdg_'):
        revisor.anotar(m, 'agente-creado', 'funcional', 'no se ve el token')
    revisor.revisar(page, m, 'agente-creado', errores)

    # D-065: desde la pestaña Ubicaciones, Editar y Cancelar vuelven a ella, con su filtro.
    page.goto(f'{URL}/inventario/ubicaciones/?q=caja')
    page.click('a:has-text("Editar")')
    page.wait_for_load_state()
    page.click('a:has-text("Cancelar")')
    page.wait_for_load_state()
    if not page.url.endswith('/inventario/ubicaciones/?q=caja'):
        revisor.anotar(m, 'ubicacion-volver', 'funcional', f'Cancelar lleva a {page.url}')

    # Buscar la categoría al escribir (D-050): sin tildes, con el teclado, y la lista abierta
    # pasa por axe.
    page.goto(f'{URL}/inventario/nuevo/')
    page.fill('#id_categoria-buscar', 'potenciometro')
    revisor.revisar(page, m, 'buscador-abierto', errores)
    page.keyboard.press('ArrowDown')
    page.keyboard.press('Enter')
    elegida = page.evaluate(
        """() => {
            const s = document.getElementById('id_categoria');
            return [s.options[s.selectedIndex].textContent,
                    document.getElementById('id_categoria-buscar').value];
        }"""
    )
    if not elegida[0].endswith('Potenciómetros') or elegida[0] != elegida[1]:
        revisor.anotar(m, 'buscador-abierto', 'funcional', f'no elige al escribir: {elegida}')

    # Publicación con fecha y sin dirección (BLG-5).
    page.goto(f'{URL}/proyectos/2/articulo/')
    page.fill('#id_fecha_publicacion', '2026-11-30')
    enviar(page, 'button:has-text("Guardar")')
    if 'Falta la dirección del artículo.' not in page.content():
        revisor.anotar(m, 'publicacion-con-errores', 'funcional', 'no aparece el error')
    revisor.revisar(page, m, 'publicacion-con-errores', errores)

    # Categoría sin nombre (D-054).
    page.goto(f'{URL}/config/categorias/nueva/')
    page.click('button:has-text("Guardar")')
    page.wait_for_load_state()
    if 'Hay errores en el formulario' not in page.content():
        revisor.anotar(m, 'config-categoria-con-errores', 'funcional', 'no aparece el resumen')
    revisor.revisar(page, m, 'config-categoria-con-errores', errores)

    revisar_ordenar(page, revisor, m, errores)
    revisar_crear_al_vuelo(page, revisor, m, errores)
    revisar_etiquetas(page, revisor, m, errores)
    revisar_editor_markdown(page, revisor, m, errores)
    revisar_editar_ayuda(page, revisor, m, errores)
    revisar_ajustar_desde_lista(page, revisor, m, errores)

    # Pedido enviado vacío.
    page.goto(f'{URL}/pedidos/nuevo/')
    enviar(page, 'button:has-text("Guardar y seguir editando")')
    if 'Hay errores en el formulario' not in page.content():
        revisor.anotar(m, 'pedido-con-errores', 'funcional', 'no aparece el resumen de errores')
    revisor.revisar(page, m, 'pedido-con-errores', errores)

    # Subida enviada sin archivo ni título.
    page.goto(f'{URL}/inventario/1/adjuntos/nuevo/')
    enviar(page, 'button:has-text("Guardar")')
    if 'vuelva a elegirlo' not in page.content():
        revisor.anotar(m, 'subir-con-errores', 'funcional', 'no aparece el aviso del archivo')
    revisor.revisar(page, m, 'subir-con-errores', errores)

    revisar_teclado_y_tema(page, revisor, m)
    revisar_lista_con_htmx(page, revisor, m)
    contexto.close()


def revisar_crear_al_vuelo(page, revisor, modo, errores):
    """D-056: «Nueva categoría» abre una ventana; Escape la cierra y devuelve el foco; al crear,
    la lista se recarga con la nueva elegida y el foco vuelve al campo."""
    nombre = f'Ópticos {modo}'  # Una por modo: los nombres no se repiten entre hermanas
    page.goto(f'{URL}/inventario/nuevo/')
    enlace = page.locator('[data-crear-en="id_categoria"]')
    enlace.click()
    if not esperar(page, "document.getElementById('dialogo-crear').open"):
        revisor.anotar(modo, 'crear-al-vuelo', 'funcional', 'no se abre la ventana')
        return
    if page.evaluate('document.activeElement.id') != 'id_nueva-nombre':
        revisor.anotar(modo, 'crear-al-vuelo', 'funcional', 'el foco no va al nombre')
    revisor.revisar(page, modo, 'crear-al-vuelo', errores)
    page.keyboard.press('Escape')
    cerrada = esperar(page, "!document.getElementById('dialogo-crear').open")
    if not cerrada or page.evaluate('document.activeElement.dataset.crearEn') != 'id_categoria':
        revisor.anotar(modo, 'crear-al-vuelo', 'funcional', 'Escape no cierra o pierde el foco')
    # Con error: la ventana vuelve con el resumen.
    enlace.click()
    esperar(page, "document.getElementById('dialogo-crear').open")
    page.click('#dialogo-crear button[type=submit]')
    esperar(page, "document.querySelector('#dialogo-crear .alert-danger') !== null")
    revisor.revisar(page, modo, 'crear-al-vuelo-con-errores', errores)
    # Crearla dentro de «Sensores».
    page.fill('#id_nueva-nombre', nombre)
    page.fill('#id_nueva-padre-buscar', 'Sensores')
    page.keyboard.press('ArrowDown')
    page.keyboard.press('Enter')
    page.click('#dialogo-crear button[type=submit]')
    if not esperar(page, "!document.getElementById('dialogo-crear').open"):
        revisor.anotar(modo, 'crear-al-vuelo', 'funcional', 'no se cierra al crear')
        return
    estado = page.evaluate(
        """() => {
            const s = document.getElementById('id_categoria');
            const u = document.getElementById('id_existencias-0-ubicacion');
            return [s.options[s.selectedIndex].textContent,
                    document.getElementById('id_categoria-buscar').value,
                    document.activeElement.id, u.value, u.options.length > 1];
        }"""
    )
    esperado = [f'Sensores › {nombre}', f'Sensores › {nombre}', 'id_categoria-buscar', '', True]
    if estado != esperado:
        revisor.anotar(modo, 'crear-al-vuelo', 'funcional', f'tras crear: {estado}')
    # El buscador ya la encuentra.
    page.fill('#id_categoria-buscar', 'optic ' + modo)
    if page.locator('#id_categoria-opciones [role=option]').count() != 1:
        revisor.anotar(modo, 'crear-al-vuelo', 'funcional', 'el buscador no la encuentra')


def revisar_etiquetas(page, revisor, modo, errores):
    """D-075: el selector de etiquetas. Busca entre las que existen, crea una nueva, Retroceso
    quita la última, y lo elegido se guarda. Desde la ficha, «Quitar» saca una."""
    nueva = f'probada {modo}'
    page.goto(f'{URL}/inventario/2/editar/')
    cuadro = page.locator('#id_etiquetas_texto-agregar')
    cuadro.fill('wi')
    if not esperar(
        page,
        "[...document.querySelectorAll('#id_etiquetas_texto-opciones [role=option]')]"
        ".some(o => o.textContent === 'wifi')",
    ):
        revisor.anotar(modo, 'etiquetas', 'funcional', 'no sugiere «wifi» al escribir «wi»')
        return
    revisor.revisar(page, modo, 'etiquetas-selector', errores)
    page.keyboard.press('ArrowDown')
    page.keyboard.press('Enter')
    cuadro.fill(nueva)
    page.keyboard.press('Enter')
    valor = page.evaluate("document.getElementById('id_etiquetas_texto').value")
    if 'wifi' not in valor or nueva not in valor:
        revisor.anotar(modo, 'etiquetas', 'funcional', f'tras agregar: «{valor}»')
    page.keyboard.press('Backspace')  # Con el cuadro vacío, quita la última
    valor = page.evaluate("document.getElementById('id_etiquetas_texto').value")
    if nueva in valor:
        revisor.anotar(modo, 'etiquetas', 'funcional', f'Retroceso no quita la última: «{valor}»')
    cuadro.fill(nueva)  # Sin Enter: vale igual al guardar
    page.locator('button:has-text("Guardar")').first.click()
    page.wait_for_load_state()
    chips = page.locator('#etiquetas a.etiqueta').all_inner_texts()
    if 'wifi' not in chips or nueva not in chips:
        revisor.anotar(modo, 'etiquetas', 'funcional', f'en la ficha quedaron: {chips}')
    # Desde la ficha: abrir, quitar «wifi» y guardar.
    page.click('#etiquetas summary')
    page.click('#etiquetas button[aria-label="Quitar wifi"]')
    revisor.revisar(page, modo, 'etiquetas-en-la-ficha', errores)
    page.click('button:has-text("Guardar etiquetas")')
    page.wait_for_load_state()
    chips = page.locator('#etiquetas a.etiqueta').all_inner_texts()
    if 'wifi' in chips or nueva not in chips or 'Se guardaron las etiquetas' not in page.content():
        revisor.anotar(modo, 'etiquetas', 'funcional', f'desde la ficha quedaron: {chips}')


def revisar_editor_markdown(page, revisor, modo, errores):
    """D-076: la barra pone las marcas (y Ctrl+B), las flechas recorren la barra, y la vista
    previa muestra el texto formateado al lado y se actualiza al escribir."""
    page.goto(f'{URL}/inventario/3/editar/')
    area = page.locator('#id_notas')
    area.fill('')
    area.focus()
    page.keyboard.press('Control+b')  # Sin nada elegido: «**texto en negrita**», con eso elegido
    page.keyboard.type('fuerte')
    page.keyboard.press('End')
    page.keyboard.press('Enter')
    barra = page.locator('[role=toolbar][aria-controls=id_notas]')
    barra.locator('button[aria-label="Lista"]').click()  # Línea vacía: «- elemento», elegido
    page.keyboard.type('uno')
    barra.locator('button[aria-label="Lista numerada"]').click()  # Sobre la línea con texto
    page.keyboard.type(' y más')
    valor = area.input_value()
    page.keyboard.press('Enter')
    barra.locator('button[aria-label="Título"]').click()  # Línea vacía: «## Título», elegido
    page.keyboard.type('Fin')
    barra.locator('button[aria-label="Título"]').click()  # Ya es título: se le quita la marca
    valor = area.input_value()
    if valor != '**fuerte**\n1. uno y más\nFin':
        revisor.anotar(modo, 'editor-markdown', 'funcional', f'tras Ctrl+B y Lista: {valor!r}')
    area.fill('Texto con **negrita**\n\n- uno\n- dos')
    barra.locator('button:has-text("Vista previa")').click()
    vista = page.locator('[role=region][aria-label="Vista previa de notas personales"]')
    if not esperar(
        page,
        "(() => { const v = document.querySelector('.editor-markdown-vista:not([hidden])');"
        " return v && v.querySelector('strong') && v.querySelectorAll('li').length === 2; })()",
    ):
        revisor.anotar(modo, 'editor-markdown', 'funcional', 'la vista previa no se arma')
    revisor.revisar(page, modo, 'editor-markdown', errores)
    area.focus()
    page.keyboard.press('End')
    page.keyboard.type('\n- tres')
    if not esperar(page, "document.querySelectorAll('.editor-markdown-vista li').length === 3"):
        revisor.anotar(modo, 'editor-markdown', 'funcional', 'la vista no sigue lo escrito')
    # Una sola parada de Tab en la barra; las flechas se mueven.
    primero = barra.locator('button').first
    primero.focus()
    page.keyboard.press('ArrowRight')
    if page.evaluate('document.activeElement.getAttribute("aria-label")') != 'Cursiva':
        revisor.anotar(modo, 'editor-markdown', 'funcional', 'las flechas no recorren la barra')
    if vista.count() != 1:
        revisor.anotar(modo, 'editor-markdown', 'funcional', 'la vista no tiene su nombre')


def revisar_editar_ayuda(page, revisor, modo, errores):
    """D-078: mis notas en un tema de archivo y un tema propio, con el editor común."""
    page.goto(f'{URL}/ayuda/compras/')
    page.click('a:has-text("mis notas")')
    page.fill('#id_texto', f'Compro en **AliExpress** ({modo}).')
    page.locator('button:has-text("Guardar")').first.click()
    page.wait_for_load_state()
    if not page.locator('#mis-notas strong:has-text("AliExpress")').count():
        revisor.anotar(modo, 'ayuda-notas', 'funcional', 'no se ven las notas guardadas')
    revisor.revisar(page, modo, 'ayuda-con-notas', errores)
    page.goto(f'{URL}/ayuda/nuevo/')
    page.fill('#id_titulo', f'Trucos del taller {modo}')
    page.fill('#id_texto', 'Usar **flux** siempre.')
    page.locator('button:has-text("Guardar")').first.click()
    page.wait_for_load_state()
    if f'/ayuda/trucos-del-taller-{modo}/' not in page.url or 'Tema propio' not in page.content():
        revisor.anotar(modo, 'ayuda-propio', 'funcional', f'al crear un tema: {page.url}')
    revisor.revisar(page, modo, 'ayuda-tema-propio', errores)
    page.goto(f'{URL}/ayuda/')
    if not page.locator(f'#titulo-mis-temas ~ ul a:has-text("Trucos del taller {modo}")').count():
        revisor.anotar(modo, 'ayuda-propio', 'funcional', 'no aparece en Mis temas')


def revisar_ajustar_desde_lista(page, revisor, modo, errores):
    """R3, D-082: «Ajustar» en la lista del inventario lleva a ajustar y vuelve a la lista con sus
    filtros. En el celular la columna «Acciones» no se ve (se ajusta desde la ficha)."""
    lista = f'{URL}/inventario/?stock=con'
    page.goto(lista)
    boton = page.locator('a[aria-label^="Ajustar "][href*="/ajustar/"]').first
    if modo == 'celular':
        if boton.is_visible():
            revisor.anotar(modo, 'ajustar-lista', 'funcional', 'la columna Acciones se ve')
        return
    boton.click()
    page.wait_for_load_state()
    page.select_option('#id_sentido', 'entran')
    page.fill('#id_cantidad', '1')
    page.select_option('#id_motivo', 'conteo')
    page.fill('#id_nota', f'Revisión en navegador ({modo})')
    page.locator('button:has-text("Ajustar")').click()
    page.wait_for_load_state()
    if page.url != lista or not page.locator('.alert-success').count():
        revisor.anotar(modo, 'ajustar-lista', 'funcional', f'no volvió a la lista: {page.url}')
    revisor.revisar(page, modo, 'inventario-tras-ajustar', errores)


def arrastrar(page, asa, destino, abajo):
    """Arrastra por el asa hasta la mitad de arriba o de abajo de `destino`, en pasos, como un
    mouse o un dedo de verdad (SortableJS necesita varios movimientos para reordenar)."""
    origen, caja = asa.bounding_box(), destino.bounding_box()
    page.mouse.move(origen['x'] + origen['width'] / 2, origen['y'] + origen['height'] / 2)
    page.mouse.down()
    y = caja['y'] + caja['height'] * (0.8 if abajo else 0.2)
    page.mouse.move(origen['x'] + origen['width'] / 2, y, steps=15)
    page.wait_for_timeout(200)
    page.mouse.up()


def revisar_ordenar(page, revisor, modo, errores):
    """D-055: arrastrar y subir/bajar en un árbol (se guarda al soltar, solo entre hermanas) y
    en las filas de un formulario (renumera el orden, que se guarda con el formulario)."""

    def nombres(selector):
        return page.eval_on_selector_all(selector, 'ls => ls.map(l => l.dataset.nombre)')

    primer_nivel = '.arbol:not(li .arbol) > li'
    microcontroladores = f'{primer_nivel}:first-child > .arbol > li'

    def esperar_guardado():
        listo = esperar(
            page,
            "document.querySelector('[data-estado-orden]').textContent"
            ".startsWith('Se guardó el orden')",
        )
        page.wait_for_load_state('networkidle')  # Que no quede un envío en curso al recargar
        return listo

    page.goto(f'{URL}/config/categorias/')
    antes, hijas_antes = nombres(primer_nivel), nombres(microcontroladores)
    # Botón «Bajar» de la primera: se guarda sin recargar y el foco sigue en el botón.
    boton = page.locator(f'{primer_nivel}:first-child > .arbol-nodo [data-mover="1"]')
    boton.click()
    if not esperar_guardado():
        revisor.anotar(modo, 'ordenar-arbol', 'funcional', 'el botón Bajar no guarda')
    revisor.revisar(page, modo, 'ordenar-arbol', errores)
    enfocado = page.evaluate('document.activeElement.dataset.mover')
    page.reload()
    despues = nombres(primer_nivel)
    if despues[:2] != [antes[1], antes[0]] or enfocado != '1':
        revisor.anotar(modo, 'ordenar-arbol', 'funcional', f'Bajar: {despues[:2]}, foco {enfocado}')
    # «Subir» la que quedó segunda: vuelve al orden original. (Arrastrar se prueba dentro de un
    # nodo: en el primer nivel cada elemento lleva sus hijas y es muy alto para soltarlo con
    # precisión en la pantalla del celular.)
    page.evaluate("document.querySelector('[data-estado-orden]').textContent = ''")
    page.locator(f'{primer_nivel}:nth-child(2) > .arbol-nodo [data-mover="-1"]').click()
    esperar_guardado()
    page.reload()
    if nombres(primer_nivel) != antes:
        revisor.anotar(modo, 'ordenar-arbol', 'funcional', 'Subir no devolvió el orden')
    # Dentro de un nodo, arrastrar solo ordena a sus hermanas.
    page.evaluate("document.querySelector('[data-estado-orden]').textContent = ''")
    asas = page.locator(f'{microcontroladores} > .arbol-nodo .asa')
    arrastrar(
        page, asas.nth(1), page.locator(f'{microcontroladores} > .arbol-nodo').nth(0), abajo=False
    )
    esperar_guardado()
    page.reload()
    hijas = nombres(microcontroladores)
    if nombres(primer_nivel) != antes or hijas[:2] != [hijas_antes[1], hijas_antes[0]]:
        revisor.anotar(modo, 'ordenar-arbol', 'funcional', f'arrastrar dentro: {hijas[:2]}')
    page.locator(f'{microcontroladores}:first-child > .arbol-nodo [data-mover="1"]').click()
    esperar_guardado()

    # Filas de un formulario: subir la segunda especificación renumera; se guarda con el
    # formulario.
    page.goto(f'{URL}/inventario/1/editar/')
    filas = '#especificaciones > [data-ordenable-item]'
    antes = page.eval_on_selector_all(
        f'{filas} input[name$="-nombre"]', 'is => is.map(i => i.value)'
    )
    if page.locator('#id_especificaciones-0-orden').is_visible():
        revisor.anotar(
            modo, 'ordenar-filas', 'funcional', 'con JavaScript se ve el número de orden'
        )
    page.locator('#especificaciones > [data-ordenable-item]').nth(1).locator(
        '[data-mover="-1"]'
    ).click()
    revisor.revisar(page, modo, 'ordenar-filas', errores)
    valores = page.eval_on_selector_all(
        '#especificaciones > [data-ordenable-item]',
        'fs => fs.map(f => [f.querySelector(\'input[name$="-nombre"]\').value,'
        ' f.querySelector(\'input[name$="-orden"]\').value])',
    )
    if valores != [[antes[1], '0'], [antes[0], '1']]:
        revisor.anotar(modo, 'ordenar-filas', 'funcional', f'no renumera: {valores}')
    # Se deja como estaba: así las demás páginas y modos ven lo mismo.
    page.locator('#especificaciones > [data-ordenable-item]').nth(1).locator(
        '[data-mover="-1"]'
    ).click()
    page.click('button:has-text("Guardar y seguir editando")')
    page.wait_for_load_state()
    orden = page.eval_on_selector_all(
        '#especificaciones > [data-ordenable-item] input[name$="-nombre"]',
        'is => is.map(i => i.value)',
    )
    if orden != antes:
        revisor.anotar(modo, 'ordenar-filas', 'funcional', f'tras guardar: {orden}')


def esperar(page, expresion, segundos=5):
    """Espera hasta que la expresión sea verdadera. page.wait_for_function usa eval, que la CSP
    de la aplicación bloquea (bien hecho); page.evaluate no pasa por la CSP."""
    limite = time.monotonic() + segundos
    while time.monotonic() < limite:
        try:
            if page.evaluate(expresion):
                return True
        except PlaywrightError:  # La página se recargó a mitad (p. ej., Atrás): se reintenta
            pass
        time.sleep(0.05)
    return False


def revisar_lista_con_htmx(page, revisor, modo):
    """Búsqueda y paginación con HTMX: URL, total anunciado y foco."""
    page.goto(f'{URL}/inventario/')
    with page.expect_response(lambda r: 'q=esp32' in r.url):
        page.fill('#id_q', 'esp32')
    if not esperar(
        page, 'document.querySelector("#total-resultados").textContent.includes("1 componente")'
    ):
        revisor.anotar(
            modo, 'inventario', 'htmx', 'el total no anunció el resultado de la búsqueda'
        )
    if 'q=esp32' not in page.url:
        revisor.anotar(modo, 'inventario', 'htmx', f'la búsqueda no cambió la URL: {page.url}')
    if page.evaluate('document.activeElement.id') != 'id_q':
        revisor.anotar(modo, 'inventario', 'foco', 'la búsqueda sacó el foco del campo')
    if page.locator('#resultados tbody tr').count() != 1:
        revisor.anotar(modo, 'inventario', 'htmx', 'los resultados no se actualizaron')

    page.goto(f'{URL}/inventario/?q=resistencia')
    with page.expect_response(lambda r: 'pagina=2' in r.url):
        page.click('nav[aria-label="Páginas de resultados"] >> text=Siguiente')
    if not esperar(page, 'document.activeElement.id === "resultados-titulo"'):
        revisor.anotar(
            modo, 'inventario', 'foco', 'tras cambiar de página el foco no fue a Resultados'
        )
    if 'pagina=2' not in page.url:
        revisor.anotar(modo, 'inventario', 'htmx', 'la paginación no cambió la URL')
    page.go_back()
    page.wait_for_url(lambda u: 'pagina=2' not in u)
    # Iteración 13: sin copias en el historial, Atrás pide la página de nuevo; se espera que llegue.
    if not esperar(
        page, 'document.querySelector("#total-resultados").textContent.includes("página 1 de 2")'
    ):
        revisor.anotar(modo, 'inventario', 'htmx', 'Atrás no volvió a la página 1')


def revisar_teclado_y_tema(page, revisor, modo):
    page.goto(f'{URL}/')
    page.keyboard.press('Tab')
    if page.evaluate('document.activeElement.textContent.trim()') != (
        'Saltar al contenido principal'
    ):
        revisor.anotar(modo, 'inicio', 'teclado', 'el primer Tab no llega a "Saltar al contenido"')
    # Con el foco, «Saltar al contenido» flota sobre el encabezado (en el celular, sobre el botón
    # de tema); el siguiente Tab lo esconde.
    page.keyboard.press('Tab')

    # D-052: el tema se elige en Config, y se conserva al recargar.
    page.goto(f'{URL}/config/')
    for valor, tema in [('light', 'light'), ('dark', 'dark'), ('auto', None)]:
        page.check(f'#tema-{valor}')
        aplicado = page.evaluate('document.documentElement.dataset.bsTheme')
        if tema and aplicado != tema:
            revisor.anotar(modo, 'config', 'tema', f'esperaba {tema}, hay {aplicado}')
    page.check('#tema-dark')
    page.reload()
    if not page.is_checked('#tema-dark') or (
        page.evaluate('document.documentElement.dataset.bsTheme') != 'dark'
    ):
        revisor.anotar(modo, 'config', 'tema', 'el tema elegido no se conserva al recargar')
    page.check('#tema-auto')

    # «+ Nuevo» se abre y se cierra con Escape, y el foco vuelve a su botón (D-052).
    if page.locator('.desplegable > summary').is_visible():
        page.click('.desplegable > summary')
        if not page.locator('.desplegable-menu').is_visible():
            revisor.anotar(modo, 'cabecera', 'funcional', '«Nuevo» no se despliega')
        page.keyboard.press('Escape')
        if page.locator('.desplegable-menu').is_visible():
            revisor.anotar(modo, 'cabecera', 'funcional', '«Nuevo» no se cierra con Escape')


def revisar_sin_javascript(navegador, revisor, clave, carpeta):
    """Mejora progresiva: sin JavaScript se entra, se navega y el botón de tema no aparece."""
    modo = MODOS[0]
    contexto, page, errores = abrir_contexto(navegador, modo, javascript=False)
    entrar(page, 'admin', clave)
    if page.url != f'{URL}/':
        revisor.anotar(
            'sin-js', 'entrar', 'funcional', f'sin JavaScript no se puede entrar: {page.url}'
        )
    page.goto(f'{URL}/config/')
    if page.locator('[data-tema-opciones]').is_visible():
        revisor.anotar(
            'sin-js', 'config', 'funcional', 'las opciones de tema aparecen sin JavaScript'
        )
    page.goto(f'{URL}/')
    page.click('nav[aria-label="Menú principal"] >> text=Inventario')
    if not page.url.endswith('/inventario/'):
        revisor.anotar('sin-js', 'menu', 'funcional', 'el menú no navega sin JavaScript')
    page.screenshot(path=CAPTURAS / 'sin-js-inventario.png', full_page=True)
    for error in errores:
        revisor.anotar('sin-js', 'inventario', 'consola', error)
    # Crear un componente sin JavaScript.
    page.goto(f'{URL}/inventario/nuevo/')
    page.fill('#id_nombre', 'Creado sin JavaScript')
    page.select_option('#id_categoria', label='Pasivos › Resistencias')
    enviar(page, 'button:has-text("Guardar")')
    if 'Se guardó «Creado sin JavaScript»' not in page.content():
        revisor.anotar(
            'sin-js', 'nuevo', 'funcional', 'no se pudo crear un componente sin JavaScript'
        )
    # Crear un pedido sin JavaScript.
    page.goto(f'{URL}/pedidos/nuevo/')
    page.select_option('#id_tienda', label='Amazon')
    page.select_option('#id_lineas-0-componente', label='ESP32-C3 SuperMini (ESP32-C3)')
    page.fill('#id_lineas-0-cantidad', '2')
    page.fill('#id_lineas-0-precio_unitario', '4.50')
    enviar(page, 'button:has-text("Guardar")')
    if 'Se guardó el pedido «Amazon' not in page.content():
        revisor.anotar('sin-js', 'pedido-nuevo', 'funcional', 'no se pudo crear un pedido')

    # Recibir un pedido sin JavaScript: la cantidad propuesta y una ubicación elegida.
    page.goto(f'{URL}/pedidos/2/recibir/')
    page.select_option('select[name$="-ubicacion"]', label='Estante A › Caja de microcontroladores')
    enviar(page, 'button:has-text("Recibir y sumar al inventario")')
    if 'Al inventario: 50 unidades' not in page.content():
        revisor.anotar('sin-js', 'pedido-recibir', 'funcional', 'no se pudo recibir un pedido')

    # Armar un pedido desde "por comprar" sin JavaScript: los marcados salen de la lista.
    page.goto(f'{URL}/por-comprar/')
    page.click('button:has-text("Armar pedido con los marcados")')
    page.select_option('#id_tienda', label='AliExpress')
    page.fill('#id_lineas-0-precio_unitario', '2.10')
    page.fill('#id_lineas-1-precio_unitario', '0.02')
    enviar(page, 'button:has-text("Guardar")')
    if 'Salieron de «por comprar»: 2.' not in page.content():
        revisor.anotar('sin-js', 'por-comprar', 'funcional', 'no se pudo armar un pedido')

    # Descargar la base en SQLite (D-027), desde Config (D-052): un archivo válido, con datos y
    # sin usuarios.
    page.goto(f'{URL}/config/')
    with page.expect_download() as descarga:
        page.click('button:has-text("Descargar la base (SQLite)")')
    ruta = descarga.value.path()
    with sqlite3.connect(ruta) as base:
        tablas = {n for (n,) in base.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        componentes = base.execute('SELECT COUNT(*) FROM inventario_componente').fetchone()[0]
    if componentes < 30 or any(n.startswith(('auth_', 'django_')) for n in tablas):
        revisor.anotar('sin-js', 'descargar-base', 'funcional', [componentes, sorted(tablas)])

    # Instalar un material sin JavaScript: sale del inventario.
    page.goto(f'{URL}/proyectos/1/materiales/2/instalar/')
    enviar(page, 'button:has-text("Instalar")')
    if 'salió del inventario' not in page.content():
        revisor.anotar('sin-js', 'instalar', 'funcional', 'no se pudo instalar un material')

    # Entrada rápida de bitácora con foto, sin JavaScript (BIT-9).
    page.goto(f'{URL}/proyectos/2/bitacora/')
    page.select_option('#id_tipo', label='Acierto')
    page.fill('#id_texto', 'El BME280 responde en la dirección 0x76')
    page.set_input_files(
        '#id_archivo',
        files=[{'name': 'bme.png', 'mimeType': 'image/png', 'buffer': imagen_de_prueba(400, 300)}],
    )
    page.fill('#id_texto_alternativo', 'Sensor BME280 conectado por I2C')
    page.click('button:has-text("Anotar")')
    foto_bme = page.locator('img[alt="Sensor BME280 conectado por I2C"]')
    foto_bme.scroll_into_view_if_needed()  # Carga diferida (loading="lazy")
    page.wait_for_load_state('networkidle')
    if 'Se anotó' not in page.content() or not foto_bme.evaluate(
        'img => img.complete && img.naturalWidth > 0'
    ):
        revisor.anotar('sin-js', 'bitacora', 'funcional', 'no se pudo anotar con foto')

    # Inventario en CSV con los filtros de la pantalla (INV-8): las 30 resistencias, sin paginar.
    page.goto(f'{URL}/inventario/?q=resistencia')
    with page.expect_download() as descarga:
        page.click('a:has-text("(CSV para Excel)")')
    lineas = Path(descarga.value.path()).read_text(encoding='utf-8-sig').splitlines()
    if len(lineas) != 31 or not all(linea.startswith('Resistencia') for linea in lineas[1:]):
        revisor.anotar('sin-js', 'inventario-csv', 'funcional', lineas[:3])

    # Exportar el artículo del riego sin JavaScript (BLG-1, BLG-3): el .zip queda en `carpeta`
    # para revisar después el HTML exportado.
    page.goto(f'{URL}/proyectos/1/articulo/')
    with page.expect_download() as descarga:
        page.click('a:has-text("Exportar (.zip)")')
    descarga.value.save_as(carpeta / 'articulo.zip')
    with zipfile.ZipFile(carpeta / 'articulo.zip') as zip_:
        nombres = set(zip_.namelist())
    if not {'articulo.md', 'articulo.html'} <= nombres or not any(
        n.startswith('imagenes/') for n in nombres
    ):
        revisor.anotar('sin-js', 'exportar-articulo', 'funcional', sorted(nombres))

    # Objetivos de un proyecto sin JavaScript.
    page.goto(f'{URL}/proyectos/2/objetivos/editar/')
    page.fill('#id_objetivos-0-texto', 'Medir temperatura y presión')
    page.fill('#id_tareas-0-titulo', 'Soldar el BME280')
    enviar(page, 'button:has-text("Guardar"):not([name])')
    if 'Medir temperatura y presión' not in page.content():
        revisor.anotar('sin-js', 'objetivos', 'funcional', 'no se guardaron los objetivos')

    # Subir una foto sin JavaScript: llega a la ficha y se ve su miniatura.
    page.goto(f'{URL}/inventario/1/adjuntos/nuevo/')
    page.set_input_files(
        '#id_archivo',
        files=[{'name': 'foto.png', 'mimeType': 'image/png', 'buffer': imagen_de_prueba(400, 300)}],
    )
    page.fill('#id_titulo', 'Subida sin JavaScript')
    page.fill('#id_texto_alternativo', 'Otra placa azul')
    page.click('button:has-text("Guardar")')
    miniatura = page.locator('img[alt="Otra placa azul"]')
    # Es de carga diferida (loading="lazy"): se carga al acercarse a la vista.
    miniatura.scroll_into_view_if_needed()
    page.wait_for_load_state('networkidle')
    if 'Se agregó «Subida sin JavaScript»' not in page.content() or not miniatura.evaluate(
        'img => img.complete && img.naturalWidth > 0'
    ):
        revisor.anotar('sin-js', 'subir', 'funcional', 'no se pudo subir una foto sin JavaScript')
    page.click('button:has-text("Salir")')
    if '/entrar/' not in page.url:
        revisor.anotar('sin-js', 'salir', 'funcional', 'el logout no funciona sin JavaScript')
    contexto.close()


def revisar_articulo_exportado(navegador, revisor, ruta_zip):
    """El HTML exportado (D-030) también se lee bien: axe, sin desplazamiento y con sus fotos.
    Se sirve por HTTP desde la carpeta descomprimida, como lo serviría el blog (desde file://, el
    navegador no deja que axe lea las hojas de estilo)."""
    if not ruta_zip.exists():
        return  # Ya se anotó en el recorrido sin JavaScript
    carpeta = ruta_zip.parent / 'articulo'
    with zipfile.ZipFile(ruta_zip) as zip_:
        zip_.extractall(carpeta)

    class Silencioso(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

    servidor = http.server.ThreadingHTTPServer(
        ('127.0.0.1', 0), functools.partial(Silencioso, directory=carpeta)
    )
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    try:
        for modo in (MODOS[0], MODOS[2]):  # Sin tema oscuro: el archivo no tiene ese tema
            contexto, page, errores = abrir_contexto(navegador, modo)
            page.goto(f'http://127.0.0.1:{servidor.server_port}/articulo.html')
            revisor.revisar(page, modo.nombre, 'articulo-exportado', errores)
            contexto.close()
    finally:
        servidor.shutdown()


# --- Programa ---


def main():
    CAPTURAS.mkdir(exist_ok=True)
    REPORTES.mkdir(exist_ok=True)
    clave = preparar_base()
    servidor = levantar_servidor()
    revisor = Revisor(AXE.read_text())
    try:
        with sync_playwright() as p:
            navegador = p.chromium.launch()
            for modo in MODOS:
                revisar_modo(navegador, revisor, modo, clave)
            with tempfile.TemporaryDirectory() as carpeta:
                revisar_sin_javascript(navegador, revisor, clave, Path(carpeta))
                revisar_articulo_exportado(navegador, revisor, Path(carpeta) / 'articulo.zip')
            navegador.close()
    finally:
        servidor.terminate()
        servidor.wait(timeout=10)

    reporte = REPORTES / 'revision_navegador.json'
    reporte.write_text(json.dumps(revisor.problemas, indent=2, ensure_ascii=False))
    print(f'Páginas revisadas con axe: {revisor.revisadas} (más el recorrido sin JavaScript)')
    print(f'Capturas en {CAPTURAS.relative_to(RAIZ)}/; reporte en {reporte.relative_to(RAIZ)}')
    if revisor.problemas:
        print(f'\n{len(revisor.problemas)} problemas:')
        for problema in revisor.problemas:
            print(
                f'- [{problema["modo"]}] {problema["pagina"]} · {problema["tipo"]}: '
                f'{json.dumps(problema["detalle"], ensure_ascii=False)}'
            )
        sys.exit(1)
    print('Sin problemas: 0 violaciones de accesibilidad, consola limpia, sin desplazamiento.')


if __name__ == '__main__':
    main()
