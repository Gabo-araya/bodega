# Iteración 18 — Seguridad de la API de agentes y las subidas

| | |
|---|---|
| **Estado** | Cerrada (2026-12-26) |
| **Decisiones** | D-087 |

## Objetivo

Corregir los hallazgos de una revisión manual de la API de agentes, las subidas y el Markdown.

## Pedido y evaluación

| | Hallazgo (reproducido en la base de tests) | Gravedad |
|---|---|---|
| S1 | Con un carácter nulo en un campo, un cambio se guardaba sin quedar en el historial ni contar para el límite | Media |
| S2 | Sin token se podía llenar la base: nombres de campos sin recortar y sin límite | Media |
| S3 | Un archivo subido sin sesión llegaba a `/tmp`, sin tope | Media-baja |
| S4 | Pillow probaba cualquier formato antes de filtrar | Endurecimiento |

## Decisiones del usuario

«Arregla los tres hallazgos y limita los formatos de imagen».

## Resultado

- **`agentes/api.py`:** `_limpio()` en todo lo que se anota; sin token, sin parámetros y 20 por minuto e IP.
- **`agentes/lectura.py`:** un nulo en `etiqueta` ya no da error 500.
- **`archivos/subidas.py`:** sin sesión, `SkipFile`.
- **`compose.yaml`:** `/tmp` de 512 MB.
- **`archivos/revision.py`:** `Image.open(formats=…)`.
- **Tests:** `test_iteracion_18_seguridad.py`. 1003 tests pasan; `ruff` limpio; sin migraciones; no cambió ninguna pantalla.

## Quedó sin cambiar

`articulo.md` conserva el HTML pegado por el usuario (el `.html` sí va saneado). Un token de escritura deja que un texto con instrucciones influya en el agente: no puede borrar, y queda en el historial.
