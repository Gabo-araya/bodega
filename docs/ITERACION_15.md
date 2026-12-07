# Iteración 15 — Editar la ayuda

| | |
|---|---|
| **Estado** | Cerrada (2026-12-07) |
| **Decisiones** | D-076 a D-079 |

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
| 2 | Ayuda: «Mis notas» en cada tema y temas propios, en la búsqueda y para el agente | Hecho |
| 3 | Sesión de 30 días; revisión en navegador, documentación y cierre | Hecho |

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

### Paso 2 — Mis notas y temas propios (D-078)

- **Modelos** (`core`, migración `0003`): `NotaAyuda` (slug del tema, texto) y `TemaPropio` (título, slug fijo, texto). En la auditoría.
- **`core/ayuda.py`:** `temas()` sigue siendo solo los de archivo (en memoria); `propios()`, `todos()` (archivo y después propios), `tema(slug)` (de archivo o propio) y `notas(slug)`. `buscar()` busca en los tres (dos consultas más en la búsqueda global).
- **`core/ayuda_edicion.py`:** `editar_notas` (solo temas de archivo; vacías, se quitan), `editar_tema` (crear y editar; `slug_libre` no repite uno de archivo, uno propio ni `nuevo`) y `quitar_tema`. Reusan `core/catalogo_editar.html` (ahora con `seccion`, para el título de la pestaña) y `botones_guardar`; el editor común con el nivel de títulos de donde se muestra.
- **Páginas:** la ayuda tiene «Nuevo tema» y la sección «Mis temas»; cada tema de archivo termina en «Mis notas» (con «Agregar» o «Editar mis notas»); un tema propio dice que es propio y tiene Editar y Quitar. La lista de temas al lado los separa con «Mis temas». En el mapa del sitio y en la ayuda (01, «Su propia ayuda»).
- **Agentes:** `ayuda` marca `propio`; `ayuda_tema` trae `notas`.
- **Revisión en navegador:** `revisar_editar_ayuda` (notas en «Por comprar y pedidos» y un tema propio) y dos páginas nuevas.
- **Tests:** 942 pasan; revisión en navegador sin problemas (375 páginas).

### Paso 3 — Sesión de 30 días y cierre (D-079)

- **Sesión de 30 días** (antes 8 horas), pedido del usuario: `SESSION_COOKIE_AGE`. Vale desde la próxima vez que se entra (la sesión abierta conserva su vencimiento). «Salir» la cierra en el servidor; la ayuda (01) lo dice. El riesgo aceptado de D-012 lo menciona.
- 943 tests; revisión en navegador sin problemas (375 páginas, claro, oscuro y celular); `ruff` limpio; sin migraciones pendientes; `check --deploy` sin avisos; desplegado.

## Resultado de la iteración

**La ayuda es también del usuario:** en cada tema agrega «Mis notas» y escribe temas propios, que el buscador y el agente de IA encuentran; el texto de Bodega sigue en archivos que se actualizan con el sistema, sin tocar lo suyo. Todo campo de **Markdown tiene un editor** con barra de formato (negrita, cursiva, título, listas, enlace, código, tabla y sus atajos) y **vista previa al lado**, accesible con teclado y sin aflojar la CSP.

Además: la **sesión ya no se cierra sola** al usar vigía en el mismo equipo (cookies con nombre propio) y **dura 30 días**.

Quedaron como piezas comunes `core.editor_markdown.EditorMarkdown` (para cualquier campo de Markdown nuevo) y `static/js/editor_markdown.js`, y `core.ayuda.todos()`, `tema()` y `notas()`.

Conviene saber: la vista previa no dibuja diagramas Mermaid (en la página sí). Si un tema de archivo cambiara de slug, sus notas quedarían huérfanas: no se cambian los slugs. Los respaldos quedan fuera del proyecto (D-036): no se proponen.

## Propuesta para la iteración siguiente

De la revisión de coherencia de la iteración 13, sin elegir todavía: **R3** ajustar cantidades desde la lista; **R6** números en el inicio; **R4** fechas con el mismo formato en todas partes; **R2** ubicaciones en un solo lugar; **R9** HTTPS en la casa.
