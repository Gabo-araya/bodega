"""Fechas con un solo formato en todo Bodega (D-080, R4).

Larga en fichas y textos («6 de diciembre de 2026»), corta en listas («6 dic 2026»); con hora se
agrega «, 14:30». En las plantillas, los filtros `fecha` y `fecha_hora`
(`core/templatetags/fechas.py`).
"""

from datetime import datetime

from django.utils import timezone
from django.utils.dateformat import format as formatear
from django.utils.html import format_html

LARGA = r'j \d\e F \d\e Y'
CORTA = 'j b Y'
HORA = ', H:i'


def texto(valor, corta=False, hora=False):
    """La fecha como texto, en hora de Chile si trae zona horaria."""
    if isinstance(valor, datetime) and timezone.is_aware(valor):
        valor = timezone.localtime(valor)
    return formatear(valor, (CORTA if corta else LARGA) + (HORA if hora else ''))


def etiqueta_time(valor, corta=False, hora=False):
    """<time datetime="…">texto</time>; vacío si no hay fecha."""
    if not valor:
        return ''
    if isinstance(valor, datetime) and timezone.is_aware(valor):
        valor = timezone.localtime(valor)
    maquina = (
        valor.isoformat(timespec='seconds') if isinstance(valor, datetime) else valor.isoformat()
    )
    return format_html('<time datetime="{}">{}</time>', maquina, texto(valor, corta, hora))
