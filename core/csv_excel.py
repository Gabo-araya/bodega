"""CSV para Excel (D-024, SEG-5): separador «;», UTF-8 con BOM y a salvo de inyección de fórmulas.

Lo usan la lista de compras y el inventario.
"""

import csv
import io

from django.http import HttpResponse
from django.utils import timezone

# Excel ejecuta como fórmula una celda que empieza con estos caracteres (inyección de CSV).
INICIOS_DE_FORMULA = ('=', '+', '-', '@', '\t', '\r')


def celda_segura(valor):
    """Los textos que Excel tomaría por fórmula van con un apóstrofo delante; los números, no."""
    if isinstance(valor, str) and valor.startswith(INICIOS_DE_FORMULA):
        return "'" + valor
    return valor


def csv_para_excel(encabezados, filas):
    salida = io.StringIO()
    escritor = csv.writer(salida, delimiter=';', lineterminator='\r\n')
    escritor.writerow(encabezados)
    for fila in filas:
        escritor.writerow([celda_segura(v) for v in fila])
    return '﻿' + salida.getvalue()  # El BOM hace que Excel lea bien las tildes


def numero_decimal(valor):
    """Coma decimal: Excel en español la lee como número."""
    return str(valor).replace('.', ',')


def respuesta_csv(nombre, encabezados, filas):
    """La descarga `<nombre>-<fecha>.csv`, sin quedar en el caché (como toda descarga)."""
    respuesta = HttpResponse(
        csv_para_excel(encabezados, filas), content_type='text/csv; charset=utf-8'
    )
    respuesta['Content-Disposition'] = (
        f'attachment; filename="{nombre}-{timezone.localdate():%Y-%m-%d}.csv"'
    )
    respuesta['Cache-Control'] = 'no-store'
    return respuesta
