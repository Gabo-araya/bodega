# Iteración 6 — Blog

| | |
|---|---|
| **Estado** | En curso desde el 2026-12-05 |
| **Decisiones** | D-029, D-030, D-031 |

## Objetivo

Convertir un proyecto en el **borrador de un artículo** para el blog: solo lo publicable, sin precios ni enlaces de compra, con sus fotos, en un archivo que el blog del usuario pueda recibir. Revisarlo antes dentro de Bodega, y ver el código con colores.

## Pedido y evaluación

| N° | Pedido | Qué había | Dificultad |
|---|---|---|---|
| P1 | Código con colores (BIT-6) | Bloques de código sin colores (D-028) | Media: sin JavaScript por la CSP, y el sanitizador debe dejar pasar las clases sin abrir la puerta a otras |
| P2 | Vista previa del artículo (BLG-4) | Nada | Media: reunir lo publicable de un proyecto en un orden de artículo |
| P3 | Exportar el borrador en `.zip`: Markdown y HTML genéricos, imágenes al lado (BLG-1…3) | Las fotos ya se guardan sin EXIF (D-017) | Media |

## Decisiones del usuario

Respuestas a las preguntas del cierre de la iteración 5:

1. **Partir la iteración 6 en dos:** blog ahora, búsqueda e inicio en la 7 → D-029.
2. **El blog es propio, en Django,** tipo WordPress, y guarda sus imágenes: un Markdown genérico y un HTML genérico, con las imágenes al lado → D-030.
3. **Resaltado de código ahora** → D-031.
4. **Exportar el inventario en CSV** (iteración 7) → D-029.

## Plan por pasos

| Paso | Contenido | Estado |
|---|---|---|
| 1 | Resaltado de código en todo el Markdown (BIT-6, D-031) | Hecho |
| 2 | El artículo: reunir lo publicable de un proyecto y la vista previa (BLG-2, BLG-4) | Hecho |
| 3 | Exportar el `.zip` con Markdown, HTML e imágenes (BLG-1, BLG-3, D-030) | Hecho |
| 4 | Revisión en navegador, documentación y cierre | Pendiente |

## Resultado de cada paso

### Paso 1 — Código con colores

- **Archivos:** `core/textos.py` (extensión `codehilite`, `CLASES`, `css_del_codigo`), `static/css/codigo.css` (generado), `static/css/bodega.css`, `templates/base_comun.html`, `requirements.txt` (Pygments pasa de desarrollo a producción) y `requirements-dev.txt`; `test_files/test_iteracion_6_codigo.py`; `test_iteracion_1_ficha.py` (el bloque de código ahora va dentro de `<div class="codigo">`); `revision_navegador.py` (un bloque de Arduino de varias líneas en la bitácora de ejemplo).
- **Cómo funciona:** un bloque con lenguaje (` ```arduino `, ` ```python `, ` ```yaml `, ` ```cpp `…) se colorea en el servidor; sin lenguaje, o con uno que Pygments no conoce, queda como antes, sin adivinar. Vale para todo el Markdown del sistema: explicaciones y notas de componentes, descripciones de proyectos y bitácora. No usa JavaScript, así que la CSP no cambia.
- **Seguridad:** nh3 deja pasar `class` solo en `<span>` y `<div>`, y solo con las clases que genera Pygments (y `codigo`): una clase de Bootstrap escrita a mano en el texto (`position-fixed`, `d-none`, `alert`) se borra, así el texto no puede tapar ni esconder partes de la página.
- **Colores y contraste:** `xcode` en tema claro (también sin JavaScript) y `monokai` en oscuro, los únicos estilos de Pygments con todos sus colores sobre 4,5:1. Un test lo revisa en cada actualización de Pygments, y otro que `codigo.css` coincida con lo que genera `css_del_codigo()`.
- **Líneas largas:** se parten en vez de desplazarse de lado. axe marcó en el celular que un bloque con desplazamiento no se alcanza con el teclado; además, así no queda escondido el final de la línea.
- **Revisión en navegador:** 174 páginas, 0 problemas; capturas revisadas (entrada en claro, oscuro y celular).
- **Tests:** 463 pasan (11 nuevos); `ruff` limpio; `check --deploy` sin avisos; contenedor reconstruido con Pygments; sin migraciones.

### Paso 2 — El artículo y su vista previa

- **Archivos:** `proyectos/articulo.py` (nuevo: `consulta`, `armar`, `nombre_imagen`), `proyectos/views.py` (`articulo`, `NIVELES_VISTA_PREVIA`, pestaña Artículo), `proyectos/urls.py`, `static/css/bodega.css`; plantillas `proyectos/articulo.html` y `articulo/cuerpo.html`; `test_files/test_iteracion_6_articulo.py`; `revision_navegador.py` (portada, una entrada y una foto de la bitácora de ejemplo, publicables).
- **Qué entra (BLG-2):** del proyecto, el nombre, el resumen, la descripción, los objetivos con su estado y «cómo resultó», y los materiales (componente, cantidad y para qué). De la bitácora, solo las entradas publicables, de la más antigua a la más nueva, agrupadas en «Cómo avanzó», «Lo que salió mal» (con síntoma, causa y solución), «Lo que salió bien», «Lo que aprendí», «Decisiones» y «Notas»; cada una con sus fotos publicables. Al final, las demás fotos publicables del proyecto. La portada entra solo si es publicable.
- **Qué nunca entra:** precios, tiendas, enlaces de compra, las notas de los materiales, las tareas, lo no publicable y los archivos que no son fotos. La pestaña dice cuántas entradas y fotos quedaron fuera, y dónde marcarlas.
- **Una sola plantilla** (`articulo/cuerpo.html`) para la vista previa y para la exportación del paso 3: los niveles de título son un parámetro. En la vista previa empiezan en `<h3>`, bajo el nombre del proyecto; en la exportación, en `<h1>`.
- **Revisión en navegador:** 180 páginas, 0 problemas. En la primera captura los títulos de sección se veían como texto común y las fotos ocupaban toda la pantalla: la vista previa tiene ahora sus propios tamaños de título y fotos de hasta 24 rem de alto.
- **Tests:** 472 pasan (9 nuevos); `ruff` limpio; `check --deploy` sin avisos; sin migraciones.

### Paso 3 — Exportar el artículo

- **Archivos:** `proyectos/articulo.py` (`markdown`, `html`, `exportar`, `nombre_zip`, `ruta_exportada`), `proyectos/views.py` (`exportar_articulo`), `proyectos/urls.py`, `core/textos.py` (`correr_titulos_markdown`); plantillas `proyectos/articulo/documento.html` y `articulo.css`, y el botón en `proyectos/articulo.html`; `test_files/test_iteracion_6_exportar.py`; `revision_navegador.py`.
- **El `.zip`** (`<proyecto>-articulo-<fecha>.zip`): `articulo.md`, `articulo.html`, `articulo.css`, `codigo.css` e `imagenes/`, con las fotos publicables tal como se guardaron (ya sin metadatos, D-017) y nombres legibles (`caida-de-tension-12.jpg`). Markdown y HTML las enlazan con rutas relativas.
- **`articulo.md`:** *front matter* genérico (`title`, `date`, `tags`, `summary`, `image`, `image_alt`, `draft: true`), con los textos en JSON, que también es YAML válido: comillas o dos puntos en un nombre no lo rompen. Sin `#` de título (va en el *front matter*); las secciones en `##`, las entradas en `###` y los títulos del texto de cada entrada desde `####`, sin tocar los `#` de un bloque de código. Las tablas escapan `|`.
- **`articulo.html`:** un documento completo con `<main>` y `<article>`, generado con la misma plantilla que la vista previa (`cuerpo.html`), código coloreado y nada que apunte a Bodega. `articulo.css` es lo mínimo para leerlo por sí solo; el blog usará sus propios estilos.
- **Sin nada que publicar** no se muestra el botón, y la ruta avisa y vuelve a la vista previa.
- **Revisión en navegador:** 182 páginas, 0 problemas. Sin JavaScript se descarga el `.zip` y se revisa que traiga el Markdown, el HTML y las fotos; después, ese HTML se descomprime, se sirve por HTTP y pasa por axe en escritorio y celular. axe pidió un `<main>` en el HTML exportado.
- **Tests:** 488 pasan (16 nuevos); `ruff` limpio; `check --deploy` sin avisos; sin migraciones.
