# Iteración 5 — Bitácora

| | |
|---|---|
| **Estado** | Cerrada (2026-12-05 – 2026-12-05) |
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
| 2 | Pestaña Bitácora: entrada rápida, entrada completa y página de cada entrada con sus archivos | Hecho |
| 3 | Todas las bitácoras: lista con búsqueda y filtros (tipo, proyecto, publicable), en el menú | Hecho |
| 4 | Revisión en navegador, documentación y cierre | Hecho |

## Resultado de cada paso

### Paso 1 — Modelo y adjuntos de bitácora

- **Archivos:** `proyectos/models.py` (`TipoEntrada`, `EntradaBitacora`; migración `0002`), `proyectos/admin.py`, `archivos/models.py` (`DUENOS` y `_solo_uno_de`; migración `0005`), `archivos/views.py` (`CON_DUENO`, antes `DUENOS`), `archivos/admin.py`, `core/settings.py` (auditoría); `test_files/test_iteracion_5_modelos.py`.
- **La entrada:** fecha y hora editable (se puede anotar después), tipo, título opcional (sin título se muestra la primera línea del texto, sin marcas de Markdown y como máximo 80 caracteres), texto en Markdown obligatorio, síntoma, causa y solución (solo en los errores: en otro tipo, el formulario lo rechaza) y publicable, por defecto no.
- **Cuarto dueño de adjuntos:** la restricción "exactamente un dueño" ya no se escribe a mano: se arma desde `archivos.models.DUENOS`, y `Adjunto.dueno` también. La lista de `select_related` de las vistas de archivos se llama ahora `CON_DUENO`, para no confundirla con la otra.
- **Tests:** 410 pasan (9 nuevos); `ruff` limpio; migraciones aplicadas en la base real; `check --deploy` sin avisos; revisión en navegador sin problemas (sin pantallas nuevas en este paso).

### Paso 2 — Pestaña Bitácora

- **Archivos:** `proyectos/views.py` (`bitacora`, `entrada`, `editar_entrada`, `quitar_entrada`, `agregar_adjunto_entrada`; `_ficha` con `parcial=`), `proyectos/urls.py`, `proyectos/formularios.py` (`FormularioEntrada`, `FormularioEntradaRapida`), `proyectos/models.py` (`texto_mas_que_resumen`), `proyectos/templatetags/proyectos.py` (`tipo_entrada`), `archivos/formularios.py` (`RevisaArchivo`, sacado de `FormularioSubida`), `core/textos.py` y `core/templatetags/textos.py` (nivel de los títulos), `static/css/bodega.css`; plantillas `proyectos/{bitacora,entrada,editar_entrada,quitar_entrada}.html` y `parciales/{entrada,entradas,tipo_entrada,fecha_entrada,error_entrada}.html`; `test_files/test_iteracion_5_bitacora.py`; `revision_navegador.py`.
- **Entrada rápida (BIT-9):** arriba en el celular, a la derecha en pantallas anchas. Tipo, texto y, si se quiere, una foto con su texto alternativo (ACC-3). Solo fotos: los demás archivos van desde la página de la entrada. La entrada y la foto se guardan juntas o ninguna (`transaction.atomic`); si la foto pesa demasiado se avisa aunque el campo sea opcional.
- **Lista:** la más nueva primero, 10 por página (cada una muestra su texto completo, su error y sus fotos en pequeño); con HTMX, cambiar de página trae solo la lista. Sin título, el texto no se repite bajo el resumen.
- **Entrada completa:** fecha y hora (`datetime-local`), tipo, título, texto, publicable y, en un grupo aparte, síntoma, causa y solución (solo en los errores). Las fotos y archivos se agregan desde la página de la entrada.
- **Quitar una entrada** borra también sus archivos, después de confirmar cuántos son.
- **Títulos del Markdown:** en la lista empiezan en `<h4>` (bajo el `<h3>` de cada entrada); en la página de la entrada, en `<h2>` (bajo su `<h1>`).
- **Revisión en navegador:** 165 páginas, 0 problemas. El botón «Quitar» rojo no tenía contraste suficiente en el tema oscuro: quedó gris, como los demás. Sin JavaScript se anota una entrada rápida con foto. Se revisaron las capturas de la pestaña (claro y celular), la entrada (oscuro) y el formulario completo.
- **Tests:** 440 pasan (30 nuevos en la iteración); `ruff` limpio; `check --deploy` sin avisos; sin migraciones nuevas.

### Paso 3 — Todas las bitácoras

- **Archivos:** `proyectos/filtros.py` (`FiltrosBitacora`, `filtrar_entradas`), `proyectos/views.py` (`todas_las_bitacoras`), `proyectos/urls_bitacora.py`, `core/urls.py`, `core/menu.py` (sección Bitácora), `static/css/bodega.css`; plantillas `proyectos/todas_las_bitacoras.html` y `parciales/resultados_bitacora.html`; `test_files/test_iteracion_5_todas.py`; `revision_navegador.py`.
- **La página `/bitacora/`:** las entradas de todos los proyectos, la más nueva primero, en una tabla (entrada, proyecto, tipo y fecha). Se busca en el título, el texto, el síntoma, la causa y la solución; se filtra por tipo («todos mis errores»: `?tipo=error`), por proyecto (solo los que tienen bitácora) y por publicable. Como las demás listas: filtros en la URL, HTMX con el total anunciado y funciona sin JavaScript.
- **Menú:** con la nueva sección, a 1280 px los botones de tema y salir bajaban a una segunda línea; los enlaces del menú tienen ahora menos relleno a los lados y todo cabe en una línea.
- **Revisión en navegador:** 174 páginas, 0 problemas; capturas revisadas (claro, oscuro y celular).
- **Tests:** 452 pasan (12 nuevos); `ruff` limpio; `check --deploy` sin avisos; sin migraciones nuevas.

### Paso 4 — Cierre

- **Verificación de punta a punta** con la imagen tal como queda: 452 tests, `ruff` (estilo y formato) limpio, sin migraciones pendientes, `check --deploy` sin avisos, contenedores sanos. Desde la IP del WiFi, `/bitacora/`, la pestaña Bitácora y la página de una entrada piden sesión; la entrada rápida sin sesión se rechaza (403, sin token CSRF). La descarga en SQLite de la base real ya trae la bitácora (22 tablas, con `entrada_id` en los adjuntos). Revisión en navegador sin problemas (174 páginas en tres modos y el recorrido sin JavaScript, que ahora anota una entrada rápida con foto).
- **Lectura de seguridad de la entrada rápida:** la foto pasa por la misma revisión de contenido que toda subida (`RevisaArchivo` → `archivos.revision`: tipo real, sin EXIF, máximo de píxeles), el servidor exige que sea imagen aunque el navegador ofrezca otra cosa, el tamaño se corta mientras llega y la entrada con su foto se guarda todo o nada. El Markdown de las entradas pasa por `nh3`; el nivel de los títulos lo fija la plantilla, nunca el usuario. Las rutas de una entrada exigen que sea del proyecto de la URL (404 si no). Quitar es solo por POST, después de confirmar.
- **Documentos:** PRD (§13: BIT-1…3, BIT-5, BIT-7…9, DOC-1 y PRY-7 hechos), ARQUITECTURA, HISTORIAL, README y este documento.

## Resultado de la iteración

Cada proyecto tiene su **bitácora**: avances, errores, aciertos, aprendizajes, decisiones y notas, con fotos y archivos, y la marca publicable que usará el blog. Anotar desde el celular es un formulario de tipo, texto y foto; los errores guardan síntoma, causa y solución, y **"todos mis errores"** está a un filtro en `/bitacora/`. Quedaron como piezas comunes la revisión de un campo de archivo (`RevisaArchivo`), la lista de dueños de adjuntos de la que sale su restricción (`archivos.models.DUENOS`), el nivel de títulos del Markdown y las pestañas que responden a HTMX con un fragmento (`_ficha(parcial=…)`).

Quedó pendiente y conviene saberlo: el código se ve como bloque **sin colores** (BIT-6, D-028) y una entrada **no cita** componentes, tareas ni objetivos (BIT-4).

## Propuesta para la iteración siguiente

**Iteración 6** (PRD §12): exportación al blog, búsqueda global, inicio y exportación del inventario (BLG-1…3, BUS-1, BUS-2, INV-8, SEG-5). Es la más grande hasta ahora: se propone **partirla en dos**.

- **Iteración 6 — Blog:** exportar un proyecto como borrador de artículo en un `.zip` con el Markdown (*front matter* con título, fecha, etiquetas y resumen) y sus imágenes publicables (BLG-1…3). Solo lo publicable: descripción, objetivos y su resultado, materiales sin precios ni enlaces de compra, y la bitácora agrupada en avances, errores (con síntoma, causa y solución) y aciertos. Con una vista previa dentro del sistema (BLG-4), que es lo que permite revisar antes de exportar. Si se quiere, aquí entra el resaltado de código (BIT-6), que sirve en la vista previa y en la bitácora.
- **Iteración 7 — Encontrar:** búsqueda global desde el menú (BUS-1), un inicio útil (BUS-2: proyectos en curso, últimas entradas, pedidos en camino y proyectos que se pueden armar ahora) y exportar el inventario con los filtros de la pantalla (INV-8, SEG-5 ya resuelto en `proyectos/exportar.py`).

Preguntas para el usuario antes de empezar:

1. **¿Partir la iteración 6 en dos** (blog primero, luego búsqueda e inicio)?
2. **¿Qué generador usa o usará el blog** (Hugo, Jekyll, Astro u otro)? Cambia dónde van las imágenes y algunos campos del *front matter*; si no está decidido, se arma un Markdown genérico con las imágenes en una carpeta al lado.
3. **Resaltado de código (BIT-6):** ¿ahora, junto con la vista previa, o sigue para después?
4. **Exportar el inventario (INV-8):** ¿basta CSV para Excel, como la lista de compras (D-024), o quieres un `.xlsx` de verdad (suma una dependencia)?

Ideas para más adelante, sin iteración asignada:

- **Citar** componentes, tareas u objetivos desde una entrada (BIT-4).
- **Ajustes a mano** del inventario (INV-5) y **desmontar** un proyecto (PRY-8).
- **Instalar desde varias ubicaciones**, como al recibir un pedido.
- **Respaldo automático** semanal (OPE-1): con fotos de la bitácora, hay cada vez más que perder.
