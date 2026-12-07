# Iteración 15 — Editar la ayuda

| | |
|---|---|
| **Estado** | En curso desde el 2026-12-07 |
| **Decisiones** | D-076, D-077 |

## Objetivo

Editar la ayuda desde Bodega (P13, pedido en la iteración 12), con un editor de Markdown simple que sirva en todo Bodega.

## Decisiones del usuario

- **Quién manda sobre el texto:** «Archivos + tus notas». Los temas siguen siendo archivos que el asistente actualiza en cada paso; el usuario agrega en cada tema una sección **«Mis notas»** y puede crear **temas propios**. Nunca hay conflicto.
- **Editor:** área de texto con barra de formato y vista previa generada por el servidor (no un WYSIWYG).
- **Dónde:** en todos los campos de Markdown, no solo en la ayuda.
- **Respaldos:** fuera del proyecto (D-036, reafirmado): no se proponen.

## Plan por pasos

| Paso | Qué | Estado |
|---|---|---|
| 1 | Editor de Markdown común (barra, atajos, vista previa) en todos los campos de Markdown | Hecho |
| 2 | Ayuda: «Mis notas» en cada tema y temas propios, en la búsqueda y para el agente | Pendiente |
| 3 | Revisión en navegador, documentación y cierre | Pendiente |

## Resultado de cada paso

### Paso 1 — Editor de Markdown (D-076)

- **`core/editor_markdown.py`:** el widget `EditorMarkdown(attrs, nivel)` (un `Textarea` con `data-markdown`, `data-vista-previa` y `data-nivel`, el nivel de títulos donde se muestra el texto) y la vista `vista_previa` (`/markdown/vista-previa/`: POST con sesión y CSRF, `markdown_a_html` saneado, 413 sobre 100.000 caracteres, `no-store`).
- **Lo usan:** la explicación y las notas de un componente, la descripción de un proyecto y el texto de una entrada de bitácora (formulario completo y entrada rápida, nivel 2).
- **`static/js/editor_markdown.js`:** la barra (`role=toolbar`, `aria-controls`, una parada de Tab, flechas, Inicio y Fin) con negrita, cursiva, título, lista, lista numerada, enlace, código y tabla; Ctrl+B, Ctrl+I y Ctrl+K (`aria-keyshortcuts`). Envuelve lo elegido o pone un ejemplo elegido para escribir encima; las marcas de línea se aplican a cada línea elegida, cambian una marca por otra y se quitan si ya estaban; el cursor queda al final para no reemplazar lo escrito. Inserta con `execCommand('insertText')` (Ctrl+Z lo deshace), con `setRangeText` de respaldo. **Vista previa** (`aria-pressed`): una región con nombre, al lado desde 992 px y debajo en lo angosto, que se actualiza 0,5 s después de dejar de escribir (descarta respuestas viejas). Sin JavaScript queda el área de texto de siempre.
- La ayuda (01, «Escribir con formato») lo explica.
- **Revisión en navegador:** `revisar_editor_markdown` (Ctrl+B, lista sobre línea vacía y con texto, numerada que reemplaza la marca, título que se quita, vista previa que sigue lo escrito, flechas en la barra) con axe con la vista abierta. Encontró que la lista dejaba elegido todo lo insertado (lo siguiente lo reemplazaba) y que «numerada» sobre una lista apilaba marcas: corregidos.
- **Tests:** 932 pasan; revisión en navegador sin problemas (363 páginas).

### Arreglo — La sesión se cerraba sola (D-077)

- **Qué pasó:** el usuario editaba componentes y, segundos después, Config le pidió la contraseña. Config no tiene protección propia; la sesión del servidor seguía vigente. El navegador había dejado de mandarla: **vigía**, otro Django del mismo equipo en `localhost:8000`, usa la cookie `sessionid`, y el navegador no separa las cookies por puerto, así que al usar vigía se pisaba la de Bodega.
- **Arreglo:** `SESSION_COOKIE_NAME = 'bodega_sesion'` y `CSRF_COOKIE_NAME = 'bodega_csrf'`. Un test revisa que una cookie `sessionid` ajena no cambie nada. Al desplegarlo hubo que entrar una vez más.
- 934 tests; revisión en navegador sin problemas.
