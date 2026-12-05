"""Categorías iniciales, pedidas por el usuario al empezar la iteración 1.

Son un punto de partida: se cambian, ordenan o agregan en el admin.
"""

from django.db import migrations

# (categoría, [subcategorías]), en el orden en que se muestran.
CATEGORIAS = [
    ('Microcontroladores', ['Arduino (AVR)', 'ESP32', 'ESP8266', 'RP2040 y RP2350', 'STM32', 'ATtiny']),
    ('Computadores de placa única', ['Raspberry Pi', 'Otros']),
    (
        'Sensores',
        [
            'Temperatura, humedad y presión',
            'Movimiento y posición',
            'Distancia y presencia',
            'Luz y color',
            'Corriente y voltaje',
            'Gas y calidad del aire',
            'Otros sensores',
        ],
    ),
    (
        'Actuadores y motores',
        [
            'Motores DC',
            'Servomotores',
            'Motores paso a paso',
            'Controladores de motor',
            'Relés',
            'Bombas y solenoides',
        ],
    ),
    (
        'Comunicación',
        [
            'WiFi y Bluetooth',
            'LoRa y radio',
            'RFID y NFC',
            'Cableada (RS-485, CAN, Ethernet)',
            'Conversores USB-serie',
        ],
    ),
    ('Pantallas', ['LCD', 'OLED', 'TFT', 'Tinta electrónica', 'Matrices LED y 7 segmentos']),
    ('Iluminación', ['LED', 'LED direccionables (WS2812 y similares)']),
    ('Audio', ['Parlantes y zumbadores', 'Amplificadores', 'Micrófonos']),
    (
        'Alimentación',
        [
            'Fuentes de poder',
            'Reguladores y conversores DC-DC',
            'Baterías',
            'Cargadores y protección de baterías',
            'Paneles solares',
        ],
    ),
    (
        'Pasivos',
        ['Resistencias', 'Condensadores', 'Inductores', 'Potenciómetros', 'Cristales y osciladores'],
    ),
    (
        'Semiconductores',
        ['Diodos', 'Transistores', 'MOSFET', 'Optoacopladores', 'Circuitos integrados'],
    ),
    ('Interfaz de usuario', ['Botones e interruptores', 'Encoders', 'Teclados', 'Joysticks']),
    ('Conectores y cables', ['Cables Dupont', 'Headers', 'Borneras', 'JST', 'USB']),
    ('Prototipado', ['Protoboards', 'Placas perforadas', 'Placas de expansión']),
    ('Herramientas e instrumentos', ['Medición', 'Soldadura', 'Herramientas de mano']),
    ('Insumos', ['Estaño y flux', 'Termorretráctil', 'Tornillería y separadores']),
]


def crear(apps, schema_editor):
    Categoria = apps.get_model('inventario', 'Categoria')
    for orden, (nombre, hijas) in enumerate(CATEGORIAS, start=1):
        padre = Categoria.objects.create(nombre=nombre, orden=orden * 10)
        for orden_hija, hija in enumerate(hijas, start=1):
            Categoria.objects.create(nombre=hija, padre=padre, orden=orden_hija * 10)


def borrar(apps, schema_editor):
    # PROTECT impide borrar una categoría que ya tenga componentes: así debe ser.
    Categoria = apps.get_model('inventario', 'Categoria')
    for nombre, hijas in CATEGORIAS:
        Categoria.objects.filter(padre__nombre=nombre, padre__padre=None, nombre__in=hijas).delete()
        Categoria.objects.filter(nombre=nombre, padre=None).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('inventario', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(crear, borrar),
    ]
