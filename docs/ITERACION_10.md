# Iteración 10 — Terminar lo pendiente

| | |
|---|---|
| **Estado** | Cerrada el 2026-12-06 |
| **Decisiones** | D-046, D-047, D-048, D-049, D-050, D-051 |

## Objetivo

Cerrar lo que queda del PRD: que un mismo datasheet sirva a varios componentes sin subirlo dos veces, y anotar dónde y cuándo se publicó el artículo de un proyecto.

## Pedido y evaluación

| N° | Pedido | Qué había | Dificultad |
|---|---|---|---|
| P1 | Un documento para varios componentes (DOC-8) | Cada adjunto tiene un solo dueño (D-005) | Baja: una relación más, sin tocar el dueño |
| P2 | Registrar la publicación (BLG-5) | La pestaña Artículo, con la vista previa y la exportación | Baja |
| P3 | En qué ideas se podría usar un componente (FAC-5) | «En proyectos» en la ficha | — (descartado) |
| P4 | Diagramas con la paleta de Bodega | Los temas neutro y oscuro de Mermaid (D-041) | — (descartado) |
| P5 | Arrastrar el archivo a la página de subida (pedido durante el paso 1) | El campo de archivo del navegador | Baja: un script aparte, sin tocar la CSP |
| P6 | Escribir las primeras letras de la categoría o la ubicación y ver las opciones (pedido durante el paso 2) | Listas desplegables: el navegador solo salta por la primera letra | Media: un buscador accesible propio |
| P7 | Clonar un componente (pedido durante el paso 2) | Nada | Baja: el formulario de siempre, lleno |

## Decisiones del usuario

1. **Datasheet compartido:** se elige el documento de otro componente, sin una biblioteca aparte → D-046.
2. **Publicación:** basta con una URL (y su fecha) → D-047.
3. **Sin sugerencias** de en qué ideas se podría usar un componente, y **los diagramas siguen con los colores de Mermaid** → D-048.
4. **Arrastrar y soltar** el archivo, como paso 2; el título toma el nombre del archivo → D-049.
5. **Buscar al escribir:** un buscador propio, sin tildes, también para los componentes → D-050.
6. **Clonar:** abre el formulario nuevo con la ficha copiada, sin cantidades, fotos ni compras; los documentos se usan sin copiarlos → D-051.

## Diseño

- **Documento compartido (D-046):** el documento sigue siendo del componente que lo subió (D-005 no cambia). Otro componente lo **usa** por una relación muchos a muchos; en su ficha aparece entre sus documentos, con «de <componente>» y un enlace. Se eligen y se sueltan en una página propia, «Documentos de otros componentes», enlazada desde «Fotos y documentos». Solo documentos de componentes, no fotos. Quitar el documento en su dueño lo quita de todos: la confirmación dice cuáles lo usan. No se pidió qué pasa al quitarlo; se eligió lo que no deja documentos sin dueño.
- **Publicación (D-047):** dos campos opcionales del proyecto, la URL (con la misma revisión que los demás enlaces) y la fecha, que se anotan en la pestaña Artículo y se ven en el Resumen.

## Plan por pasos

| Paso | Contenido | Estado |
|---|---|---|
| 1 | Un documento para varios componentes (DOC-8) | Hecho |
| 2 | Arrastrar y soltar archivos (D-049) | Hecho |
| 3 | Buscar al escribir en las listas largas (D-050) | Hecho |
| 4 | Clonar un componente (D-051) | Hecho |
| 5 | Registrar la publicación (BLG-5) | Hecho |
| 6 | Revisión en navegador, documentación y cierre | Hecho |

## Resultado de cada paso

### Paso 1 — Un documento para varios componentes

- **Archivos:** `inventario/models.py` (`Componente.documentos_compartidos`), migración `inventario/0011`, `inventario/documentos.py` (nuevo: `de`, los propios y los compartidos en una consulta; `disponibles`), `inventario/formularios.py` (`FormularioDocumento`), `inventario/views.py` (`documentos`, `soltar_documento`; la ficha trae los compartidos) e `inventario/urls.py`, `archivos/views.py` (`contexto_adjuntos` acepta los compartidos; `quitar` dice quién más lo usa); plantillas `inventario/documentos.html` (nueva), `archivos/parciales/adjuntos.html` y `archivos/quitar.html`; `test_files/test_iteracion_10_documentos.py`; `test_files/revision_navegador.py` (el clon del ESP32 usa su datasheet; la ficha del clon, la página, su error y la confirmación de quitar).
- **Qué hace:** en «Fotos y documentos» de la ficha, «Usar uno de otro componente» lleva a una página que lista los que ya usa (con «Dejar de usar») y ofrece los documentos de los demás componentes, cada uno con el nombre de su dueño. En la ficha, el compartido aparece entre los documentos con «De <componente>» y solo se descarga.
- **Reglas:** solo documentos de otros componentes, no fotos ni los propios, y no dos veces (lo enviado a mano tampoco se acepta: test). Se edita y se quita solo en su dueño; quitarlo lo quita de todos y la confirmación dice cuáles lo usan (test). «Dejar de usar» es por POST y solo suelta un documento que el componente usa (otro, 404); el archivo sigue en su dueño.
- **Consultas:** la ficha trae los propios y los compartidos en la misma consulta que antes traía los propios: ningún test de consultas cambió.
- **Revisión en navegador:** 240 páginas, 0 problemas; capturas revisadas (la página en claro, la ficha del clon en el celular, la confirmación de quitar en oscuro). Si ya no quedaban documentos por elegir, un envío a mano no mostraba su error: ahora el formulario aparece cuando hay errores (test).
- **Tests:** 645 pasan (10 nuevos); `ruff` limpio; migración aplicada en la base real; `check --deploy` sin avisos.

### Paso 2 — Arrastrar y soltar archivos

- **Archivos:** `static/js/soltar_archivo.js` (nuevo), `static/css/bodega.css` (`.zona-soltar`), `templates/base_comun.html` (lo carga), `archivos/formularios.py` y `proyectos/formularios.py` (los campos de archivo llevan `data-soltar`); `test_files/test_iteracion_10_soltar.py`; `test_files/revision_navegador.py` (suelta un PDF en la página de subida y revisa el campo, el título y el aviso).
- **Qué hace:** en «Agregar archivo» (de un componente, un pedido, un proyecto o una entrada), el campo queda en un recuadro que dice «Arrastre el archivo a esta página o elíjalo con el botón», y se resalta al arrastrar un archivo sobre la página. Al soltarlo en cualquier parte, llega al campo y se anuncia «Archivo listo: …»; si se sueltan varios, se usa el primero y se avisa. Si el título está vacío, toma el nombre del archivo sin su extensión (también al elegirlo con el botón); si se cambia el archivo, el título cambia solo si nadie lo escribió. La entrada rápida de la bitácora también acepta la foto soltada.
- **Seguridad:** el script no envía nada: solo pone el archivo en el campo, y el servidor lo revisa igual que siempre. Sin código ni estilos en línea; la CSP no cambia.
- **Accesibilidad:** el campo de siempre sigue siendo el camino del teclado y del lector de pantalla; el aviso de lo soltado va en una región `role="status"`. Sin JavaScript, la página es la de antes.
- **Revisión en navegador:** 243 páginas, 0 problemas; capturas revisadas (con el archivo soltado en claro, y en oscuro).
- **Tests:** 648 pasan (3 nuevos); `ruff` limpio; `check --deploy` sin avisos.

### Paso 3 — Buscar al escribir

- **Archivos:** `static/js/buscador.js` (nuevo), `static/css/bodega.css` (`.buscador`), `templates/base_comun.html` (lo carga), `core/formularios.py` (`buscable()`), `inventario/formularios.py` (categoría, ubicación y `elegir_componente`), `proyectos/formularios.py` (el componente de los materiales) y `compras/formularios.py` (la ubicación al recibir); `test_files/test_iteracion_10_buscador.py`; `test_files/revision_navegador.py` (escribe «potenciometro», elige con las flechas y Enter, y pasa axe con la lista abierta).
- **Qué hace:** la categoría y la ubicación del componente, el componente de las líneas de pedido y de los materiales, y la ubicación al recibir un pedido son un cuadro con la flecha de una lista: al escribir, muestra las opciones que tienen cada palabra en cualquier parte, sin tildes («potenciometro» encuentra «Pasivos › Potenciómetros»), hasta 50 a la vez. Se elige con el mouse o con las flechas y Enter (Enter no envía el formulario); Escape cierra la lista. Si al salir del cuadro lo escrito deja una sola opción, queda elegida. Los filtros de las listas siguen siendo listas comunes.
- **Accesibilidad:** patrón «combobox» de ARIA 1.2: la etiqueta del campo nombra el cuadro y la lista, la opción activa se anuncia con `aria-activedescendant`, y la ayuda y los errores siguen ligados. El resumen de errores lleva al cuadro. Cada opción mide 44 px de alto para el dedo.
- **Seguridad:** el `<select>` oculto es lo que se envía, y el servidor valida como siempre; lo escrito que no es una opción deja el campo vacío. Sin código ni estilos en línea.
- **Revisión en navegador:** 246 páginas, 0 problemas; capturas revisadas (la lista abierta en claro y en oscuro, el formulario en el celular). Sin JavaScript se crea un componente y un pedido con las listas de siempre.
- **Tests:** 652 pasan (4 nuevos); `ruff` limpio; `check --deploy` sin avisos.

### Paso 4 — Clonar un componente

- **Archivos:** `inventario/clonar.py` (nuevo: `iniciales`, `documentos` y `FormularioDocumentosDelOriginal`), `inventario/views.py` (`editar_componente` acepta `?desde=<pk>`; guarda la copia y los documentos marcados en una transacción), plantillas `inventario/editar.html` e `inventario/componente.html` (botón «Clonar»); `test_files/test_iteracion_10_clonar.py`; `test_files/revision_navegador.py` (la página de clonar el ESP32-C3).
- **Qué hace:** «Clonar», junto a «Editar» en la ficha, abre «Nuevo componente, copia de «…»» con el nombre terminado en «(copia)», la categoría, el modelo, el fabricante, el resumen, la explicación, las notas, las etiquetas, el mínimo, las especificaciones y los enlaces ya escritos. Al final, los documentos del original (los propios y los que usa), marcados, para usarlos sin copiarlos (DOC-8). No se copian las existencias, las fotos ni las compras, y nada se crea hasta guardar.
- **Reglas:** solo se aceptan documentos del original (otro, enviado a mano, no se guarda: test); el original no cambia (test); un original que no existe es un 404.
- **Revisión en navegador:** 247 páginas, 0 problemas; capturas revisadas (la página en claro).
- **Tests:** 658 pasan (6 nuevos); `ruff` limpio; `check --deploy` sin avisos.

### Paso 5 — Registrar la publicación

- **Archivos:** `proyectos/models.py` (`Proyecto.url_publicacion`, con `CampoURL`, y `fecha_publicacion`), migración `proyectos/0005`, `proyectos/formularios.py` (`FormularioPublicacion`), `proyectos/views.py` (`articulo` acepta POST), `proyectos/admin.py`; plantillas `proyectos/articulo.html`, `proyectos/proyecto.html` y `proyectos/parciales/publicacion.html` (nueva); `test_files/test_iteracion_10_publicacion.py`; `test_files/revision_navegador.py` (el riego publicado el 30 de noviembre; la publicación con fecha y sin dirección).
- **Qué hace:** la pestaña Artículo tiene «Publicación», con «Publicado el 30 de noviembre de 2026 en …» y un formulario con la dirección y la fecha. Sin fecha, es la de hoy; con fecha y sin dirección, avisa. Borrar ambas la quita. El Resumen muestra «Artículo» con el enlace, solo si se publicó.
- **Reglas:** la dirección pasa por `CampoURL` (solo http y https; sin esquema, se completa con https://: test); el formulario solo toca esos dos campos (test). Duplicar un proyecto no copia la publicación (test). El artículo exportado no la incluye. Bodega sigue sin publicar nada.
- **Revisión en navegador:** 252 páginas, 0 problemas; capturas revisadas (el Artículo publicado en claro, el error en el celular).
- **Tests:** 667 pasan (8 nuevos); `ruff` limpio; migración aplicada en la base real; `check --deploy` sin avisos.

### Paso 6 — Cierre

- **Verificación de punta a punta** con la imagen tal como queda: 667 tests, `ruff` (estilo y formato) limpio, sin migraciones pendientes (todas aplicadas en la base real), `check --deploy` sin avisos y contenedores sanos. Desde la IP del WiFi, los documentos de otros componentes, clonar y la pestaña Artículo piden sesión, y un POST a «Dejar de usar» sin sesión se rechaza (403); `buscador.js` y `soltar_archivo.js` se sirven como estáticos. Revisión en navegador sin problemas: 252 páginas en tres modos, el recorrido sin JavaScript (se crea un componente y un pedido con las listas de siempre) y el artículo exportado.
- **Lectura de seguridad de la iteración:** usar un documento de otro componente solo acepta documentos ajenos y no fotos, y soltarlo solo suelta uno propio; quitarlo en su dueño lo quita de todos, avisando. Clonar no crea nada hasta guardar, y la copia y sus documentos se guardan juntos. La dirección de la publicación pasa por `CampoURL` (solo http y https). Los dos scripts nuevos no envían nada por su cuenta: dejan el valor en el campo y el servidor valida como siempre. Ninguno aflojó la CSP.
- **Requisitos:** DOC-8 y BLG-5 hechos; FAC-5 cerrado sin las sugerencias (D-048). Además, tres pedidos del usuario durante la iteración: arrastrar y soltar archivos (D-049), buscar al escribir (D-050) y clonar componentes (D-051).
- **Documentos:** PRD (§12 y §13), HISTORIAL, README, ARQUITECTURA y este documento.

## Resultado de la iteración

**El PRD queda completo:** todo requisito está hecho o descartado por decisión del usuario, salvo los respaldos automáticos (OPE-1), que siguen siendo manuales por D-036. Un mismo **datasheet sirve a varios componentes** sin subirlo dos veces, y cada proyecto anota **dónde y cuándo se publicó** su artículo. Además, la carga de datos es más rápida: el archivo se **arrastra** a la página, las listas largas se **buscan al escribir** (sin tildes) y un componente se **clona** para partir del parecido. Quedaron como piezas comunes `inventario/documentos.py`, `inventario/clonar.py`, `core.formularios.buscable()`, `static/js/buscador.js` y `static/js/soltar_archivo.js`.

Por decisión del usuario (D-048), no hay sugerencias de en qué ideas se podría usar un componente, y los diagramas siguen con los colores de Mermaid.

Conviene saber: un documento compartido se edita y se quita solo en el componente que lo subió, y quitarlo lo quita de todos. El buscador muestra hasta 50 opciones a la vez; escribir más afina la lista. Arrastrar funciona cuando la página tiene un solo campo de archivo. Las categorías y las ubicaciones todavía se editan solo en el admin de Django.

## Propuesta para la iteración siguiente

El PRD está completo. Lo siguiente nace del uso:

**Iteración 11 — Categorías y ubicaciones a mano:** una página propia en Bodega para cada árbol, pedida por el usuario al cerrar esta iteración.

- Ver el árbol completo, con cuántos componentes hay en cada categoría o ubicación.
- Agregar, renombrar, mover a otro padre y ordenar, sin pasar por el admin.
- Quitar solo lo que está vacío (sin componentes, existencias ni hijas); si no, decir qué tiene.

Preguntas para el usuario antes de empezar:

1. **Dónde:** ¿en el menú (por ejemplo, «Inventario › Categorías» y «Ubicaciones»), o enlazadas desde la lista del inventario?
2. **Ordenar:** ¿con un número de orden, como hoy en el admin, o con botones «subir» y «bajar»? Arrastrar para ordenar necesita JavaScript y una alternativa con teclado.
3. **Quitar algo que no está vacío:** ¿se impide (y se dice qué tiene), o se ofrece mover su contenido a otra antes de quitarla?
4. **Crear desde el formulario:** ¿quieres poder crear una categoría o una ubicación nueva sin salir del formulario del componente, cuando no está en la lista?

Ideas para más adelante, sin iteración asignada:

- Respaldos automáticos, si cambia D-036.
- Repartir lo disponible de los equivalentes buscando el mejor reparto, si el orden de creación llega a molestar.
