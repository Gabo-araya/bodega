# Iteración 19 — Dependencias y etiquetas duplicadas

| | |
|---|---|
| **Estado** | Cerrada (2026-12-26) |
| **Decisiones** | Ninguna nueva |

## Resultado

- **Producción:** asgiref 3.14.0, psycopg 3.3.11, django-axes 9.1.1, django-auditlog 3.4.3, Markdown 3.11.5, Pygments 2.21.1.
- **Desarrollo:** playwright 1.66.1, ruff 0.17.8 y `pip-audit` 2.10.1, ahora anotado.
- **Django** sigue en 5.2.20, el último parche de la LTS.
- **Datos:** `resistor` quedó en `resistencia`, `button` en `boton` e `ink display` en `ink_display`.
- **Comprobado:** 1003 tests pasan, `ruff` limpio, revisión en navegador sin problemas.

## Quedó sin cambiar

`pip-audit` marca CVE-2026-137940 en pillow 13.0.0, sin versión corregida publicada. Afecta a la división de `ImageMath`, que Bodega no usa.
