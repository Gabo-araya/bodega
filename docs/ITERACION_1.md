# Iteración 1 — Catálogo e inventario

| | |
|---|---|
| **Estado** | Cerrada (2026-12-05 – 2026-12-05) |
| **Decisiones** | D-014, D-015 |

## Objetivo

Saber **qué componentes hay y dónde están**: un catálogo de componentes con su descripción y especificaciones, las existencias por ubicación, y una lista con búsqueda y una ficha para consultarlo rápido.

## Pedido y evaluación

| N° | Pedido | Qué había | Dificultad |
|---|---|---|---|
| P1 | Cargar las categorías iniciales propuestas al cerrar la iteración 0 | Nada | Baja: una migración de datos |
| P2 | Seguir con la iteración 1 del PRD: CAT-1…3, CAT-9, INV-1…4, INV-6 | El esqueleto de la iteración 0 y la sección "Inventario" provisional | Media |

Las preguntas sobre las ubicaciones y la carga inicial quedaron sin respuesta. Se supone: **ubicaciones creadas por el usuario en el admin**, en los niveles que quiera, sin ubicaciones de partida, y **carga a mano**. Ambos supuestos se pueden cambiar sin rehacer nada.

## Decisiones del usuario

- Cargar las categorías iniciales propuestas (pregunta 1 de la iteración 0).

Decisiones tomadas por el asistente siguiendo los principios del proyecto, que el usuario puede revertir:

- **D-014:** en esta iteración, los componentes y las existencias **se crean y editan en el admin** de Django ("Admin primero"). Las pantallas a medida son para **consultar**: la lista con búsqueda y la ficha, que tiene un enlace para editar.
- **D-015:** el **disponible** de un componente suma las existencias en estado nuevo y usado. Las dañadas y las guardadas para repuesto se muestran, pero no cuentan como disponibles.

## Diseño

### Modelos (app `inventario`)

| Modelo | Campos | Notas |
|---|---|---|
| `Categoria` | nombre, padre, orden | Jerárquica. Nombre único entre hermanas |
| `Ubicacion` | nombre, padre, descripcion, orden | Jerárquica, igual que `Categoria` (base abstracta común) |
| `Componente` | nombre, categoria, fabricante, modelo, resumen, explicacion (Markdown), notas, activo | Desactivar en vez de borrar (CAT-9) |
| `Especificacion` | componente, nombre, valor, unidad, orden | Pares nombre–valor–unidad (CAT-3) |
| `Enlace` | componente, titulo, url | Solo `http` y `https` (CAT-6, SEG-3) |
| `Existencia` | componente, ubicacion, estado, cantidad, nota | Una fila por componente + ubicación + estado (D-001) |

Relaciones con historial con `PROTECT`: no se borra una categoría con componentes, ni una ubicación o un componente con existencias.

### Lo que no cambia

El login, el menú y la seguridad de la iteración 0. Las demás secciones siguen siendo provisionales.

## Plan por pasos

| Paso | Contenido | Estado |
|---|---|---|
| 1 | App `inventario`: modelos, admin, auditoría y categorías iniciales | Hecho |
| 2 | `core/htmx.py` y `core/listas.py`; lista de inventario con búsqueda, filtros y paginación (HTMX) | Hecho |
| 3 | Ficha del componente, con su explicación en Markdown sanitizado (adelanta SEG-2) | Hecho |
| 4 | Revisión en navegador, documentación y cierre | Hecho |

## Resultado de cada paso

### Paso 1 — Modelos, admin y categorías iniciales

- **Archivos:** app `inventario` (`models.py`, `admin.py`, `apps.py`, migraciones `0001_initial`, `0002_categorias_iniciales` y `0003_enlace_campo_url`); `core/models.py` (`CampoURL`); `core/settings.py` (app y auditoría); `test_files/test_iteracion_1_inventario.py`.
- **Modelos:** `Categoria` y `Ubicacion` comparten la base abstracta `Jerarquia` (ruta "Estante A › Caja 1", sin ciclos y con nombre único entre hermanas, también en el primer nivel). `Componente` tiene `ComponenteQuerySet` con `activos()` y `con_cantidades()` (total y disponible, D-015). `Existencia` es única por componente + ubicación + estado.
- **`CampoURL`** en `core/models.py`: solo `http` y `https` (SEG-3), y si se escribe sin esquema se completa con `https://`. Reemplaza al ajuste `FORMS_URLFIELD_ASSUME_HTTPS`, que Django 5.2 marca como obsoleto. De ahí la migración `0003`.
- **Admin (D-014):** categorías y ubicaciones con su ruta y búsqueda. El componente se edita en una sola página, con sus especificaciones, existencias y enlaces en línea, y la lista muestra el disponible. Hay además una lista de todas las existencias para ver qué hay en cada caja.
- **Categorías iniciales:** 16 categorías con 69 subcategorías (85 en total), en una migración de datos. Se cambian en el admin.
- **Auditoría:** los seis modelos.
- **Base real:** migraciones aplicadas dentro del contenedor.
- **Tests:** 70 pasan (22 nuevos); `ruff check .` limpio; `check --deploy` sin avisos nuevos; revisión en navegador sin problemas.

### Paso 2 — Lista de inventario

- **Archivos:** `core/htmx.py`, `core/listas.py`, `core/formularios.py` (`marcar_errores`), `core/menu.py` e `core/urls.py` (Inventario deja de ser provisional); `inventario/filtros.py`, `inventario/views.py`, `inventario/urls.py`, `inventario/models.py` (`en_orden_de_arbol`, `con_descendientes`); `templates/inventario/lista.html` y `parciales/` (`resultados`, `total`, `lista`); `templates/parciales/paginacion.html`; `static/js/listas.js`; `static/css/bodega.css`; `test_files/test_iteracion_1_lista.py` y `revision_navegador.py`.
- **La lista responde "¿qué hay y dónde?":** cada componente muestra el disponible, el total si hay dañados o de repuesto, "Sin disponible" con texto y cada ubicación con su ruta, cantidad y estado.
- **Filtros en la URL:** búsqueda, categoría y ubicación (con lo que está dentro), disponible y página. Funciona sin JavaScript; con HTMX pide solo los resultados, actualiza la URL y anuncia el total en una región `role="status"` que no se reemplaza. El foco se queda en la búsqueda mientras se escribe y va a "Resultados" al cambiar de página.
- **Revisión en navegador:** ahora carga 31 componentes de prueba y revisa además la búsqueda con HTMX (URL, total y foco), la paginación (foco, URL y botón Atrás) y dos páginas más con axe. Las capturas mostraron cortes de palabra en cualquier letra a 390 px: el enlace "Editar" pasó bajo el nombre del componente y los cortes ahora llevan guion (`hyphens: auto`).
- `wait_for_function` de Playwright usa `eval`, que la CSP bloquea: el script espera con `page.evaluate`.
- **Tests:** 100 pasan (26 nuevos), entre ellos que el número de consultas no crece con las filas; `ruff check .` limpio; revisión en navegador sin problemas (33 páginas).

### Paso 3 — Ficha del componente

- **Dependencias nuevas:** `Markdown` 3.11.4 y `nh3` 0.3.8, sin dependencias indirectas.
- **Archivos:** `core/textos.py` y `core/templatetags/textos.py` (`markdown_seguro`); `inventario/views.py` (`componente`), `inventario/urls.py`, `inventario/models.py` (`get_absolute_url`, que también da al admin su "Ver en el sitio"); `templates/inventario/componente.html`; en la lista, el nombre enlaza a la ficha; `static/css/bodega.css`; `test_files/test_iteracion_1_ficha.py` y `revision_navegador.py`.
- **Ficha:** ruta de navegación; nombre, modelo, categoría y fabricante; aviso si está desactivado; disponible y total; existencias por ubicación (con su nota bajo la ubicación); especificaciones; explicación y notas en Markdown; enlaces externos en otra pestaña, avisado al lector de pantalla; fechas de registro y modificación.
- **Markdown seguro (SEG-2, adelantado de la iteración 2):** `markdown` convierte y `nh3` deja solo una lista blanca de etiquetas y atributos. Los títulos empiezan en `<h3>` para respetar la jerarquía de la página, sin `id` (podrían chocar con los de la página), sin imágenes y con enlaces solo `http`, `https` o `mailto`, con `rel="noopener noreferrer nofollow"`. Un test prueba diez ataques conocidos.
- **Lo que encontró la revisión:** axe marcó los enlaces apilados de la lista (nombre y "Editar") por medir menos de 24 px de alto (WCAG 2.2, 2.5.8); ahora miden 24 px. En las capturas, los títulos del Markdown se veían más grandes que el de su sección y la columna "Nota", casi siempre vacía, apretaba la tabla en el celular: se ajustó el tamaño y la nota pasó bajo la ubicación.
- **Tests:** 124 pasan (24 nuevos); `ruff check .` limpio; revisión en navegador sin problemas (39 páginas).

### Paso 4 — Cierre

- **Verificación final:** 124 tests; `ruff check .` limpio; `makemigrations --check` sin cambios; `check --deploy` sin avisos (4 silenciados por D-012); migraciones `0001` a `0003` aplicadas en la base real; revisión en navegador sin problemas (39 páginas en tres modos, más el recorrido sin JavaScript).
- **PRD:** nueva sección 13 con el estado de cada requisito; la iteración 2 ya no incluye SEG-2 (adelantado).
- `README.md` e `HISTORIAL.md` al día.

## Resultado de la iteración

Bodega ya responde **"¿qué tengo y dónde está?"**: se cargan componentes en el admin (con especificaciones, existencias por ubicación y enlaces), se buscan y filtran en la lista, y cada uno tiene su ficha con la explicación en Markdown seguro. Quedaron como piezas comunes `render_htmx`, `core/listas.py`, la paginación, `CampoURL` y `markdown_seguro`, que usarán las próximas secciones.

## Propuesta para la iteración siguiente

**Iteración 2 — Adjuntos** (PRD §12): fotos, datasheets, manuales, pinouts y diagramas asociados a cada componente (y más adelante a proyectos, entradas de bitácora y pedidos, D-005). Imágenes reprocesadas al subirlas, sin metadatos EXIF (GPS) y con miniatura; archivos validados por su contenido; entregados solo con sesión; SVG solo como descarga; texto alternativo obligatorio. Requisitos DOC-1…3, DOC-5, DOC-6, SEG-4, ACC-3 y CAT-5. Suma la dependencia `Pillow`.

Preguntas para el usuario antes de empezar:

1. **Tamaño máximo por archivo:** se propone **20 MB** (alcanza para datasheets y manuales en PDF y fotos de celular). ¿Hay archivos más grandes, como proyectos de KiCad comprimidos?
2. **Formatos:** además de JPG, PNG, WebP y PDF, ¿cuáles usas? Propuesta de "solo descarga": `.fzz` (Fritzing), `.kicad_*`, `.zip`, `.ino`, `.py`, `.txt`, `.svg`.
3. **Fotos desde el celular:** el celular ya puede entrar a `http://192.168.1.4:8001/` si está en el WiFi de la casa. ¿Se quiere que el formulario abra directo la cámara para sacar la foto del componente?
4. **¿Cómo fue cargar componentes en el admin?** Si toma más de 2 minutos o resulta incómodo, se reevalúa D-014 y se hace un formulario propio.

Ideas para más adelante, sin iteración asignada:

- **Respaldo automático** semanal con un `systemd timer` (OPE-1 está parcial).
- **Etiquetas QR** para las cajas (INV-9).
- **Importar una planilla** de componentes, si existe.
