"""CSV para Excel (D-024): separador «;», UTF-8 con BOM y a salvo de inyección de fórmulas."""

import csv
import io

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
