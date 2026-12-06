# Iteración 11 — Ordenar la casa

| | |
|---|---|
| **Estado** | Cerrada el 2026-12-06 |
| **Decisiones** | D-052, D-053, D-054, D-055, D-056, D-057, D-058, D-059 |

## Objetivo

Que Bodega sea más cómoda de usar todos los días: un menú más corto, con la búsqueda siempre a la vista; categorías, ubicaciones y tiendas editables sin el admin; ordenar arrastrando; crear una categoría o una ubicación sin salir del formulario; y reconocer cada componente por su foto en el inventario.

## Pedido y evaluación

| N° | Pedido | Qué había | Dificultad |
|---|---|---|---|
| P1 | Menú: sin «Inicio» (el logo lleva ahí), «Por comprar» y «Pedidos» dentro de Inventario, la búsqueda en la cabecera, una sección «Config» con el tema y el enlace al admin | Ocho secciones en el menú, el botón de tema en la cabecera | Media |
| P2 | El resaltado del tema oscuro, naranjo en vez de rosado | Salmón (D-034) | Baja: ajustar la paleta y su contraste |
| P3 | Categorías y ubicaciones editables en Config; quitar solo lo vacío | Solo en el admin (D-016) | Media: dos árboles |
| P4 | Ordenar arrastrando, en todos lados fuera del admin | Un número de orden | Media: biblioteca, teclado y formularios de filas |
| P5 | Crear una categoría o una ubicación al vuelo, en una ventana, y recargar la lista con HTMX | Nada | Media |
| P6 | Una miniatura de la foto de cada componente en el inventario, y elegir cuál si hay varias | Nada | Baja |
| P7 | «Publicable» marcado al subir una imagen (pedido durante el paso 1) | Desmarcado | Baja |
| P8 | Subir archivos `.md` a los componentes, urgente (pedido durante el paso 2) | No se aceptaban | Baja: es texto, como el código |

## Decisiones del usuario

1. **Navegación** (P1 y las mejoras propuestas, aceptadas): el menú queda en Inventario, Proyectos, Bitácora y Config; la búsqueda, como un cuadro en la cabecera (también en el celular, sobre el menú); «+ Nuevo» en la cabecera; Salir visible, solo con su ícono. Inventario tiene pestañas «Componentes · Por comprar · Pedidos», con lo pendiente contado. Config es una página con Categorías, Ubicaciones, Tiendas, Tema, Descargar la base y Admin → D-052.
2. **Naranjo en el oscuro:** a criterio, con contraste AA → D-053.
3. **Categorías, ubicaciones y tiendas** en Config; arrastrar solo ordena entre hermanas, y el padre se cambia con «Mover a…»; solo se quita lo vacío → D-054.
4. **Ordenar arrastrando** con SortableJS (en `static/vendor/`, verificado), con botones «subir» y «bajar» como alternativa sin arrastrar (WCAG 2.5.7). En los árboles se guarda al soltar; en objetivos, tareas y especificaciones, al guardar el formulario → D-055.
5. **Crear al vuelo** solo categorías y ubicaciones, no componentes → D-056.
6. **Foto representativa:** la miniatura de la foto elegida, o de la primera si no se eligió → D-057.
7. **Publicable por defecto** al subir, también la foto de la entrada rápida; va con el paso 1 → D-058.
8. **Markdown como adjunto**, urgente; va con el paso 2 → D-059.

## Diseño

- **Cabecera (D-052):** logo (al inicio), menú, cuadro de búsqueda (GET a `/buscar/`, con su etiqueta), «+ Nuevo» (un `<details>`: componente, pedido, proyecto) y Salir (ícono, con nombre para el lector de pantalla). En el celular, el cuadro de búsqueda va siempre a la vista, sobre el botón «Menú».
- **Config (D-052):** `/config/`, con el tema (tres opciones: automático, claro, oscuro; sin JavaScript no se muestran), enlaces a Categorías, Ubicaciones y Tiendas, Descargar la base (que deja el inicio) y Admin (solo para el personal).
- **Inventario (D-052):** las pestañas aparecen en el inventario, en «Por comprar» (que conserva sus pestañas Anotados · Lista de compras) y en Pedidos; el menú marca Inventario en las tres.
- **Paleta (D-053):** en el oscuro, el naranjo reemplaza al salmón en el menú, las pestañas, los botones principales y los enlaces, en un tono que llegue a 4,5:1.
- **Árboles (D-054, D-055, D-056):** una página por árbol con sus nodos anidados, cuántos componentes tiene cada uno, y agregar, renombrar, mover, ordenar y quitar. El formulario del componente ofrece «Nueva categoría» y «Nueva ubicación» en un `<dialog>` cargado con HTMX.
- **Foto (D-057):** `Componente.foto`, una de sus imágenes, elegida en su formulario como la portada de un proyecto (D-023); la lista del inventario muestra la miniatura.

## Plan por pasos

| Paso | Contenido | Estado |
|---|---|---|
| 1 | Navegación: menú, cabecera, Config y pestañas del inventario (D-052); «publicable» al subir (D-058) | Hecho |
| 2 | Naranjo en el tema oscuro (D-053); archivos Markdown (D-059) | Hecho |
| 3 | Categorías, ubicaciones y tiendas en Config (D-054) | Hecho |
| 4 | Ordenar arrastrando (D-055) | Hecho |
| 5 | Crear categorías y ubicaciones al vuelo (D-056) | Hecho |
| 6 | Foto representativa en el inventario (D-057) | Hecho |
| 7 | Revisión en navegador, documentación y cierre | Hecho |

## Resultado de cada paso

### Paso 1 — Navegación

- **Archivos:** `core/menu.py` (cuatro secciones; cada una con sus `prefijos`), `core/views.py` y `core/urls.py` (`config`), `templates/core/config.html` (nueva), `templates/base.html` (cabecera), `templates/core/inicio.html` (sin «Descargar la base»), `compras/templatetags/compras.py` (`pestanas_inventario`), `templates/inventario/parciales/pestanas.html` (nueva) y las listas del inventario, «Por comprar», la lista de compras y Pedidos; `static/js/tema.js` (opciones en Config), `static/js/desplegables.js` (nuevo), `static/css/bodega.css`, `templates/base_comun.html`; `archivos/formularios.py` y `proyectos/formularios.py` (D-058); `test_files/test_iteracion_11_navegacion.py`; seis tests de iteraciones anteriores siguen al menú nuevo (el menú, «Por comprar», la búsqueda, el inicio, la descarga de la base y el menú del celular); `test_files/revision_navegador.py` (Config; el tema se prueba en Config; «+ Nuevo» se abre y se cierra con Escape; la base se descarga desde Config).
- **Qué hace:** el menú es Inventario, Proyectos, Bitácora y Config; el logo lleva al inicio. La cabecera tiene el cuadro de búsqueda (en el celular, siempre a la vista, sobre «Menú»), «+ Nuevo» (componente, pedido, proyecto) y Salir, solo con su ícono. Inventario muestra las pestañas «Componentes · Por comprar · Pedidos», con lo anotado y lo que falta recibir contados, y el menú marca Inventario en las tres. Config tiene el tema (automático, claro u oscuro), los enlaces a categorías, ubicaciones y tiendas (por ahora en el admin; el paso 3 les da páginas propias), descargar la base (que dejó el inicio) y el admin, solo para el personal.
- **Publicable (D-058):** «Agregar archivo» llega con «Publicable» marcado, y la foto de la entrada rápida se guarda publicable.
- **Accesibilidad:** la búsqueda tiene su etiqueta; Salir y el logo dicen qué hacen al lector de pantalla; «+ Nuevo» es un `<details>` que funciona sin JavaScript y, con él, se cierra con Escape devolviendo el foco. Los contadores dicen qué cuentan.
- **Revisión en navegador:** 255 páginas, 0 problemas; capturas revisadas (Pedidos con sus pestañas en claro, el inventario en el celular, Config en oscuro).
- **Tests:** 673 pasan (12 nuevos; las secciones del menú pasan de ocho a cuatro, y con ellas sus tests por sección); `ruff` limpio; `check --deploy` sin avisos.

### Paso 2 — Naranjo en el tema oscuro y archivos Markdown

- **Archivos:** `static/css/paleta.css` (el salmón pasa a mandarina, `--bodega-mandarina`); `archivos/revision.py` (`md` entre los textos) y `archivos/formularios.py` (la ayuda del campo); `test_files/test_iteracion_11_markdown.py`.
- **Naranjo (D-053):** en el tema oscuro, el menú y la pestaña actuales, los botones principales, los enlaces, la paginación, el foco y las casillas marcadas son mandarina `#F5A04B`: 8,3:1 sobre el fondo, 6,3:1 sobre las barras y 8,3:1 con el texto azul marino encima. El naranja quemado sigue solo en detalles sin texto. El código coloreado conserva sus colores: en él, el naranjo ya es el de los textos, y las palabras clave se confundirían con ellos.
- **Markdown (D-059):** «Agregar archivo» acepta `.md` en componentes, pedidos, proyectos y entradas. Se revisa como texto UTF-8 (un binario con esa extensión se rechaza: test) y se entrega como `text/plain`, siempre como descarga: el HTML que traiga no se ejecuta (test). Se desplegó apenas pasaron los tests, por la urgencia.
- **Revisión en navegador:** 255 páginas, 0 problemas; capturas revisadas (Pedidos en oscuro).
- **Tests:** 676 pasan (3 nuevos); `ruff` limpio; `check --deploy` sin avisos.

### Paso 3 — Categorías, ubicaciones y tiendas en Config

- **Archivos:** `core/catalogos.py` (lo común: editar, y quitar solo lo vacío); `core/urls_config.py` (rutas `/config/categorias/`, `/config/ubicaciones/`, `/config/tiendas/`, con nombres `config:…`); `inventario/config.py` (el árbol y su formulario); `compras/config.py` (las tiendas); plantillas `core/catalogo_editar.html`, `core/catalogo_quitar.html`, `inventario/arbol.html`, `inventario/parciales/arbol.html` (recursiva), `compras/tiendas.html`; CSS `.arbol`; `test_files/test_iteracion_11_config.py`.
- **Árbol:** cada nodo con cuántos componentes tiene (sin contar los de adentro), «Agregar dentro», «Editar» y «Quitar». Se arma con una sola consulta.
- **Mover:** en el formulario, «Dentro de» (combobox) ofrece todo el árbol menos el nodo y sus descendientes; el modelo lo vuelve a revisar. Arrastrar para ordenar queda para el paso 4.
- **Quitar:** solo si nada lo usa. Lo que lo impide lo cuenta el `Collector` de Django con las claves `PROTECT` («1 ubicación», «3 componentes», «1 pedido»), así que una relación nueva también cuenta sin tocar este código. El borrado va en una transacción y, si algo lo empezó a usar entretanto, se vuelve a explicar.
- **Admin:** Config ya no enlaza al admin para esto; los avisos «Todavía no hay ubicaciones» llevan a crear la primera en Config. El admin sigue disponible para el personal.
- **Revisión en navegador:** 276 páginas (seis nuevas y el formulario con errores), 0 problemas; capturas revisadas (árbol claro, en celular y «no se puede quitar» en oscuro).
- **Tests:** 697 pasan (16 nuevos); `ruff` limpio; sin migraciones; `check --deploy` sin avisos.

### Paso 4 — Ordenar arrastrando

- **Archivos:** SortableJS 1.15.7 (MIT) en `static/vendor/sortable/`, bajado con `test_files/descargar_vendor.py` (SHA-512 del registro) y con sus huellas en `static/vendor/VERSIONES.md`; `static/js/ordenar.js`; plantillas `parciales/ordenar.html` (asa y botones) y `parciales/estado_orden.html` (región de estado); `parciales/filas.html` e `inventario/parciales/arbol.html`; `core/filas.py` (`ConOrden`, que antes estaba en `proyectos/formularios.py`, y `Seccion.ordenable`); `inventario/config.py` (`reordenar` y la vista `ordenar`); CSS `.asa`, `.ordenar-controles`, `.texto-accion`; `test_files/test_iteracion_11_ordenar.py`.
- **Árboles:** cada nivel se ordena por separado: arrastrar solo cambia el orden entre hermanas; para cambiar de lugar está «Dentro de». Al soltar, o al usar las flechas, se envían con HTMX los ids de todas las hermanas; el servidor exige que sean exactamente las de un lugar (si otra ventana cambió el árbol, no guarda y lo dice) y responde dónde quedó, en la región de estado.
- **Filas de formulario:** especificaciones, objetivos y tareas. Solo las filas guardadas se arrastran; las flechas y el arrastre renumeran el campo orden, que queda oculto, y se guarda con el formulario. Una fila nueva sin orden va al final (`ConOrden`, ahora también en las especificaciones).
- **Sin arrastrar (WCAG 2.5.7):** «Subir» y «Bajar» con el nombre de lo que mueven; el foco se queda en el botón (se mueve la vecina, no el elemento) y la región de estado dice el lugar nuevo. Sin JavaScript no aparecen y se ordena escribiendo el número, como antes.
- **Celular:** las acciones del árbol muestran solo su icono (el texto sigue para el lector de pantalla) y los nombres largos cortan línea: el árbol ya no se desborda.
- **Hallazgo:** Django no aplica `Meta.ordering` a las consultas con agregados (`annotate` con `Count`): el árbol de Config y la lista de tiendas salían sin orden. Ahora llevan `order_by` explícito.
- **Revisión en navegador:** 282 páginas, 0 problemas. Nuevas verificaciones: el botón «Bajar» guarda sin recargar y deja el foco en el botón; arrastrar por el asa (en pasos, también en el modo celular) devuelve el orden; arrastrar dentro de un nodo no mueve a los de afuera; en las filas, «Subir» renumera y el orden se guarda con el formulario. Capturas revisadas (árbol claro, filas en oscuro, ubicaciones en celular).
- **Tests:** 712 pasan (15 nuevos); un test del paso 3 compara ahora sin espacios, porque la plantilla del árbol cambió su sangría. `ruff` limpio; sin migraciones; `check --deploy` sin avisos.

### Paso 5 — Crear categorías y ubicaciones al vuelo

- **Archivos:** `inventario/config.py` (`crear_al_vuelo`, `_al_vuelo`; `FormularioNodo` con `ConOrden`); `inventario/formularios.py` (los campos categoría y ubicación); plantillas `parciales/campo.html` (el enlace), `parciales/dialogo_crear.html`, `core/parciales/catalogo_dialogo.html` y `core/parciales/catalogo_campos.html` (los campos, comunes a la página de Config y a la ventana); `static/js/crear_al_vuelo.js`; `static/js/buscador.js` (vuelve a leer sus opciones con `buscable:actualizar` y prepara lo que llega con HTMX); CSS `.dialogo`; `test_files/test_iteracion_11_al_vuelo.py`.
- **Cómo funciona:** bajo «Categoría» y bajo cada «Ubicación» de las existencias hay «Nueva categoría» o «Nueva ubicación». Abre una ventana (`<dialog>` modal, fuera del formulario del componente) con nombre, «Dentro de» y, en las ubicaciones, la descripción; la nueva va al final de sus hermanas. Al crearla, se recargan todas las listas de ese catálogo en la página, conservando lo elegido en cada una; la del campo de origen queda con la nueva y el foco vuelve a ese campo. Con errores, la ventana vuelve con el resumen y el foco en el campo con error. Escape o «Cancelar» cierran sin crear nada y devuelven el foco al enlace.
- **Sin JavaScript:** el enlace abre la página de Config en otra pestaña, para no perder lo ya escrito en el formulario.
- **Detalles:** en la ventana los campos llevan el prefijo `nueva-`, para que sus ids no choquen con los del componente; la misma dirección entrega la página o la ventana según `HX-Request`, con `Vary` para el caché. Una categoría o ubicación nueva creada en Config sin número de orden ahora también va al final (antes, con 0, quedaba primera). La ayuda de «Dentro de» dice «Dónde va» al crear y «Para moverla» al editar.
- **Revisión en navegador:** 288 páginas, 0 problemas. Nuevas verificaciones: la ventana se abre con el foco en el nombre (y pasa axe, también con errores); Escape la cierra y devuelve el foco al enlace; al crear, la categoría queda elegida, el buscador la muestra y la encuentra, el foco vuelve al campo y las listas de ubicaciones siguen sin elegir. Capturas revisadas (oscuro con errores, celular).
- **Tests:** 723 pasan (11 nuevos); `ruff` limpio; sin migraciones; `check --deploy` sin avisos.

### Paso 6 — Foto representativa en el inventario

- **Archivos:** `inventario/models.py` (`Componente.foto`, su `clean` y `ComponenteQuerySet.con_foto()`); migración `inventario/0012_foto_representativa`; `inventario/formularios.py` (el campo «Foto representativa»); `inventario/views.py` (lista y ficha con `con_foto()`); plantillas `inventario/parciales/resultados.html`, `inventario/editar.html` y `archivos/parciales/adjuntos.html`; CSS `.miniatura-lista`, `.miniatura-vacia`; `test_files/test_iteracion_11_foto.py`.
- **Cuál se ve:** la elegida en «Editar» (entre sus fotos, como la portada de un proyecto, D-023) o, sin elegir, la primera de sus fotos en el orden de su ficha. `con_foto()` la calcula con una subconsulta: la lista sigue con una sola consulta para todas las filas (test). Si se quita la foto elegida, vuelve a ser la primera (`SET_NULL`). El campo solo aparece si el componente ya tiene fotos; al clonar no se copia.
- **En la lista:** un cuadrado de 56 px (40 px en el celular) a la izquierda del nombre, recortado al centro, con la miniatura que ya existe. Es decorativa (`alt` vacío: el nombre está al lado) y se carga a medida que se ve (`loading="lazy"`). Sin foto, un cuadrado con un icono mantiene alineadas las filas; en el celular no se muestra, para dejar el espacio al nombre.
- **En la ficha:** la foto que se ve en la lista dice «se ve en la lista».
- **Revisión en navegador:** 288 páginas, 0 problemas, en tres pasadas seguidas. Se corrigieron dos carreras de la revisión misma: recargar antes de que terminara el envío del orden y leer la página antes de que llegara la respuesta del formulario con errores. Arrastrar dentro de un nodo en el modo celular, repetido seis veces, envía siempre solo a sus hermanas. Capturas revisadas (lista clara, celular, ficha oscura).
- **Tests:** 731 pasan (8 nuevos); `ruff` limpio; migración aplicada; `check --deploy` sin avisos.

### Paso 7 — Cierre

- **Verificación de punta a punta** con la imagen tal como queda: 731 tests, `ruff` (estilo y formato) limpio, sin migraciones pendientes (todas aplicadas en la base real), `check --deploy` sin avisos y contenedores sanos. Desde la IP del WiFi, Config y sus catálogos piden sesión, y un POST sin sesión a ordenar o a crear al vuelo se rechaza (403); SortableJS, `ordenar.js` y `crear_al_vuelo.js` se sirven como estáticos. Revisión en navegador sin problemas: 288 páginas en tres modos, el recorrido sin JavaScript y el artículo exportado.
- **Lectura de seguridad de la iteración:** quitar una categoría, una ubicación o una tienda la revisa el `Collector` de Django con todas las claves `PROTECT`, también las futuras, y el borrado va en una transacción. Ordenar exige exactamente las hermanas de un lugar (con `select_for_update`), así que no mueve nodos de otro lado. Crear al vuelo usa el mismo formulario y validación que Config; el evento va en un encabezado como JSON escapado y los nombres entran a las listas como texto (`new Option`), nunca como HTML. Los mensajes del servidor pasan por `format_html`. La foto representativa solo acepta una imagen del mismo componente (`clean`, y la lista solo ofrece esas). Un `.md` se entrega como texto y como descarga, con `nosniff`. SortableJS entra verificado por SHA-512 y huella; ninguna pieza aflojó la CSP.
- **Requisitos:** DOC-2 suma `.md` (D-059). El resto son mejoras de uso pedidas por el usuario (D-052 a D-058).
- **Documentos:** PRD (§12 y §13), HISTORIAL, README, ARQUITECTURA y este documento.

## Resultado de la iteración

Bodega es **más cómoda para el día a día**. El menú tiene cuatro secciones y la **búsqueda está siempre a la vista**; «+ Nuevo» crea un componente, un pedido o un proyecto desde cualquier página, y el inventario reúne **Componentes · Por comprar · Pedidos** en pestañas con lo pendiente contado. **Config** junta el tema, la descarga de la base, el admin y, sobre todo, **categorías, ubicaciones y tiendas editables sin el admin**: el árbol con cuántos componentes tiene cada una, mover con «Dentro de» y quitar solo lo vacío, diciendo qué tiene. Todo lo que tiene orden se **ordena arrastrando**, con flechas como alternativa. Desde el formulario de un componente se **crea una categoría o una ubicación al vuelo**, y cada componente se **reconoce por su foto** en la lista. El tema oscuro resalta en **naranjo**. Además, lo que se sube llega publicable y se aceptan archivos **Markdown**.

Quedaron como piezas comunes `core/catalogos.py` (editar y quitar lo vacío, para cualquier catálogo), `core.filas.ConOrden` y `Seccion.ordenable`, `static/js/ordenar.js` (árboles y filas), `static/js/crear_al_vuelo.js`, `Componente.objects.con_foto()` y la región de estado `parciales/estado_orden.html`.

Conviene saber: arrastrar solo ordena entre hermanas; para cambiar de lugar, «Dentro de». En los formularios, el orden se guarda con el formulario y solo se arrastran las filas ya guardadas. Crear al vuelo solo existe en el formulario del componente. Django no aplica `Meta.ordering` a las consultas con agregados: las que cuentan llevan `order_by` explícito.

## Propuesta para la iteración siguiente

El PRD está completo y no hay pedidos pendientes. Lo siguiente nace del uso; algunas ideas, para elegir:

- **Ver el Markdown en la ficha:** hoy un `.md` solo se descarga; podría mostrarse formateado, pasando por el mismo saneamiento que la explicación (`core/textos.py`).
- **Crear al vuelo también al recibir un pedido** (la ubicación de cada línea) y una **tienda** al crear un pedido, reutilizando `crear_al_vuelo.js`.
- **La lista del inventario en el celular:** como tarjetas en vez de tabla, para que los nombres no se corten.
- **Respaldos automáticos**, si cambia D-036.
- **Repartir lo disponible de los equivalentes** buscando el mejor reparto, si el orden de creación llega a molestar.

Preguntas para el usuario antes de empezar: ¿cuál de estas te sirve más, o qué notaste usándola esta semana?
