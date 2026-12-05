# Iteración 5 — Bitácora

| | |
|---|---|
| **Estado** | En curso desde el 2026-12-05 |
| **Decisiones** | D-028 |

## Objetivo

Registrar en cada proyecto sus **avances, errores y aciertos**, con fotos, para escribir después los artículos del blog. Escribir una entrada desde el celular debe tomar pocos pasos, y debe haber un lugar donde encontrar todas las entradas ("todos mis errores").

## Pedido y evaluación

| N° | Pedido | Qué había | Dificultad |
|---|---|---|---|
| P1 | Entradas con fecha, tipo, título y Markdown; fotos y archivos; marca publicable (BIT-1…3, BIT-7) | El modelo estaba en el PRD §6; la pestaña Bitácora faltaba en la ficha (PRY-7) | Media: cuarto dueño de adjuntos |
| P2 | Entrada rápida: tipo, texto y foto (BIT-9) | Nada | Media: un formulario que sube un archivo y crea la entrada a la vez, todo o nada |
| P3 | Errores con síntoma, causa y solución (BIT-5) | Nada | Baja |
| P4 | Todas las bitácoras, filtrables (BIT-8) | Nada | Baja: el patrón de listas |

## Decisiones del usuario

Respuestas a las preguntas del cierre de la iteración 4:

1. **La bitácora es solo de proyectos** → D-028.
2. **Código con colores, para después** (iteración del blog, BIT-6) → D-028.
3. **Sí, un lugar donde encontrar todas las bitácoras** → BIT-8 se adelanta (D-028).

## Diseño

| Modelo | Campos | Notas |
|---|---|---|
| `EntradaBitacora` (`proyectos`) | proyecto, fecha (fecha y hora, editable: se puede anotar después), tipo, título (opcional), texto (Markdown), síntoma, causa, solución, publicable | Tipos: avance, error, acierto, aprendizaje, decisión, nota. Síntoma, causa y solución solo se piden en los errores. Publicable, por defecto no (BIT-7) |
| `Adjunto.entrada` | cuarto dueño | La restricción "exactamente un dueño" se arma desde la lista de dueños |

## Plan por pasos

| Paso | Contenido | Estado |
|---|---|---|
| 1 | Modelo de la entrada, adjuntos de bitácora, admin | Hecho |
| 2 | Pestaña Bitácora: entrada rápida, entrada completa y página de cada entrada con sus archivos | Pendiente |
| 3 | Todas las bitácoras: lista con búsqueda y filtros (tipo, proyecto, publicable), en el menú | Pendiente |
| 4 | Revisión en navegador, documentación y cierre | Pendiente |

## Resultado de cada paso

### Paso 1 — Modelo y adjuntos de bitácora

- **Archivos:** `proyectos/models.py` (`TipoEntrada`, `EntradaBitacora`; migración `0002`), `proyectos/admin.py`, `archivos/models.py` (`DUENOS` y `_solo_uno_de`; migración `0005`), `archivos/views.py` (`CON_DUENO`, antes `DUENOS`), `archivos/admin.py`, `core/settings.py` (auditoría); `test_files/test_iteracion_5_modelos.py`.
- **La entrada:** fecha y hora editable (se puede anotar después), tipo, título opcional (sin título se muestra la primera línea del texto, sin marcas de Markdown y como máximo 80 caracteres), texto en Markdown obligatorio, síntoma, causa y solución (solo en los errores: en otro tipo, el formulario lo rechaza) y publicable, por defecto no.
- **Cuarto dueño de adjuntos:** la restricción "exactamente un dueño" ya no se escribe a mano: se arma desde `archivos.models.DUENOS`, y `Adjunto.dueno` también. La lista de `select_related` de las vistas de archivos se llama ahora `CON_DUENO`, para no confundirla con la otra.
- **Tests:** 410 pasan (9 nuevos); `ruff` limpio; migraciones aplicadas en la base real; `check --deploy` sin avisos; revisión en navegador sin problemas (sin pantallas nuevas en este paso).
