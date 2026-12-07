"""R4, D-080: un solo formato de fecha. Larga en fichas, corta en listas; siempre en <time>."""

import re
from datetime import UTC, date, datetime
from pathlib import Path

import pytest
from django.template import Context, Template, TemplateSyntaxError

from compras.models import Pedido, Tienda
from core.fechas import etiqueta_time, texto
from inventario.models import Categoria, Componente

pytestmark = pytest.mark.django_db
RAIZ = Path(__file__).resolve().parent.parent

# 7 dic 02:30 UTC es 6 dic 23:30 en Santiago (verano, UTC-3).
NOCHE = datetime(2026, 12, 7, 2, 30, tzinfo=UTC)


def test_textos():
    assert texto(date(2026, 12, 6)) == '6 de diciembre de 2026'
    assert texto(date(2026, 12, 6), corta=True) == '6 dic 2026'
    assert texto(NOCHE, hora=True) == '6 de diciembre de 2026, 23:30'
    assert texto(NOCHE, corta=True, hora=True) == '6 dic 2026, 23:30'


def test_time_con_fecha_para_maquinas():
    assert (
        etiqueta_time(date(2026, 3, 1)) == '<time datetime="2026-03-01">1 de marzo de 2026</time>'
    )
    assert etiqueta_time(NOCHE, corta=True) == (
        '<time datetime="2026-12-06T23:30:00-03:00">6 dic 2026</time>'
    )
    assert etiqueta_time(None) == ''


def test_filtros():
    t = Template("{% load fechas %}{{ f|fecha }}|{{ f|fecha:'corta' }}|{{ f|fecha_hora:'corta' }}")
    salida = t.render(Context({'f': NOCHE}))
    assert '>6 de diciembre de 2026<' in salida and '>6 dic 2026<' in salida
    assert '>6 dic 2026, 23:30<' in salida


def test_estilo_desconocido():
    with pytest.raises(TemplateSyntaxError):
        Template("{% load fechas %}{{ f|fecha:'larguisima' }}").render(Context({'f': NOCHE}))


def test_ninguna_plantilla_formatea_fechas_a_mano():
    a_mano = [
        str(p.relative_to(RAIZ))
        for p in (RAIZ / 'templates').rglob('*.html')
        if re.search(r'\|date\b', p.read_text())
    ]
    assert a_mano == []


def test_nombre_del_pedido():
    p = Pedido.objects.create(
        tienda=Tienda.objects.create(nombre='T'), fecha_compra=date(2026, 1, 5)
    )
    assert str(p) == 'T del 5 de enero de 2026'


def test_ficha_con_fecha_larga(cliente_admin):
    c = Componente.objects.create(nombre='ESP32', categoria=Categoria.objects.first())
    ficha = cliente_admin.get(c.get_absolute_url()).content.decode()
    assert re.search(r'Registrado el <time datetime="[^"]+">\d+ de \w+ de \d{4}</time>', ficha)
    assert re.search(r'modificado el <time datetime="[^"]+">\d+ de \w+ de \d{4}, \d\d:\d\d<', ficha)
