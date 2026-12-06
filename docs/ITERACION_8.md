# Iteración 8 — Mantener el inventario al día

| | |
|---|---|
| **Estado** | Cerrada el 2026-12-05 |
| **Decisiones** | D-036, D-037, D-038, D-039, D-040, D-041 |

## Objetivo

Que lo registrado **siga siendo cierto** (ajustes a mano con su motivo) y completar lo que falta para usar Bodega día a día: saber qué proyectos están cerca de poder armarse, etiquetar componentes, conocer el costo de un proyecto, citar desde la bitácora y dibujar diagramas en el Markdown.

## Pedido y evaluación

| N° | Pedido | Qué había | Dificultad |
|---|---|---|---|
| P1 | Ajustes a mano con motivo (INV-5) | `AjusteInventario`, que solo creaba la instalación de un material | Baja: el modelo existe |
| P2 | Filtro «se puede armar / falta poco / falta mucho» en la lista de proyectos (FAC-2) | `armables` y `factibilidad` (iteraciones 4 y 7) | Media: calcularlo para toda la lista sin una consulta por proyecto |
| P3 | Etiquetas en los componentes (CAT-4) | Las etiquetas de los proyectos (`core.Etiqueta`) | Baja: reusar el modelo y el campo |
| P4 | Costo estimado de un proyecto (PRY-6) | Los precios de las líneas de pedido, en CLP o USD (D-020) | Media: qué precio usar y cómo pasar los dólares a pesos |
| P5 | Citar componentes, tareas u objetivos desde una entrada (BIT-4) | Entradas en Markdown | Media: una sintaxis de cita segura con nh3 |
| P6 | Diagramas Mermaid en el Markdown (DOC-4) | Markdown sin diagramas | Media: una biblioteca de JavaScript grande, con CSP estricta y sin JavaScript |

## Decisiones del usuario

1. **Sin respaldos automáticos, sin desmontar proyectos y sin calificar compras:** es un proyecto personal y local → D-036.
2. **Entran también** etiquetas en componentes, costo de un proyecto, citas en la bitácora y diagramas Mermaid.
3. **Ajustes a mano:** motivo de una lista fija con nota, desde la ficha del componente → D-037.
4. **Etiquetas en los componentes,** las mismas de los proyectos → D-038.
5. **Costo de un proyecto:** con la última compra de cada componente, todo incluido (envío e impuestos repartidos según lo pagado en pesos); todos los materiales, desglosados por situación; en la pestaña Materiales, y el total en el Resumen. **Sin lidiar con la inflación:** cada precio queda asociado al semestre de su compra; y que sea lo más genérico posible → D-039.

6. **Citas en la bitácora:** se eligen en el formulario de la entrada completa (componentes de los materiales, tareas y objetivos), se ven como enlaces en la entrada, y lo citado muestra las entradas que lo citan → D-040.
7. **Diagramas Mermaid en el navegador:** la biblioteca servida desde Bodega, solo en las páginas con un diagrama y con el tema claro u oscuro; sin JavaScript se ve el código; el artículo exportado conserva el bloque para el blog → D-041.

## Plan por pasos

| Paso | Contenido | Estado |
|---|---|---|
| 1 | Ajustes a mano con su motivo (INV-5) | Hecho |
| 2 | Filtro de factibilidad en la lista de proyectos (FAC-2) | Hecho |
| 3 | Etiquetas en los componentes (CAT-4) | Hecho |
| 4 | Costo estimado de un proyecto (PRY-6) | Hecho |
| 5 | Citas en la bitácora (BIT-4) | Hecho |
| 6 | Diagramas Mermaid (DOC-4) | Hecho |
| 7 | Revisión en navegador, documentación y cierre | Hecho |

## Resultado de cada paso

### Paso 1 — Ajustes a mano

- **Archivos:** `inventario/models.py` (`MotivoAjuste`, `MOTIVOS_QUE_SACAN`; en `AjusteInventario`, el texto `motivo` pasa a `nota` y `motivo` es de la lista), migraciones `inventario/0006` (renombre, generado por Django), `0007` (el campo nuevo) y `0008` (los ajustes que ya existían eran instalaciones), `inventario/servicios.py` (nuevo: `ajustar`), `inventario/formularios.py` (`FormularioAjuste`), `inventario/views.py` (`ajustar`; la ficha trae los ajustes), `inventario/urls.py`, `inventario/admin.py` (filtro por motivo), `proyectos/servicios.py` (`instalar` usa el motivo «instalado»); plantillas `inventario/ajustar.html` (nueva) e `inventario/componente.html`; `test_files/test_iteracion_8_ajustes.py`, `test_iteracion_4_materiales.py`; `test_files/revision_navegador.py` (un ajuste de ejemplo, la página y su error).
- **Qué hace:** en la ficha del componente, cada fila de «Cuántos hay y dónde» tiene «Ajustar». Ahí se elige si salen o entran, cuántas, el motivo y una nota. Debajo de las existencias, «Ajustes» muestra los 10 más recientes (los de instalación enlazan al proyecto); todos están en el admin, filtrables por motivo.
- **Reglas:** no pueden salir más de las que hay en esa ubicación; los motivos de pérdida no suman (para eso, «conteo corregido» u «otro»); «otro» pide la nota; «instalado» no se elige a mano. En una transacción con la existencia bloqueada: dos envíos seguidos no restan dos veces. Puede dejar el disponible bajo lo reservado en proyectos, como un daño: la ficha lo muestra.
- **«Salen / entran» en vez de un número negativo:** se lee bien en voz alta y no se equivoca el signo. El texto «Ajustar» de cada fila nombra la ubicación y el estado para el lector de pantalla.
- **Revisión en navegador:** 198 páginas, 0 problemas; capturas revisadas (el formulario con error en oscuro; la ficha en el celular, donde «Ajustar» se partía con guion y se dejó en una línea).
- **Tests:** 545 pasan (13 nuevos); `ruff` limpio; migraciones aplicadas en la base real (no tenía ajustes); `check --deploy` sin avisos.

### Paso 2 — Factibilidad en la lista de proyectos

- **Archivos:** `proyectos/servicios.py` (`cuanto_falta` y `FALTA_POCO`; `armables` ahora se apoya en ella y ya no pide los materiales precargados), `proyectos/filtros.py` (filtro «Con lo disponible»), `proyectos/views.py` (cuánto falta a cada proyecto de la página), `core/inicio.py`, plantillas `proyectos/lista.html` y `proyectos/parciales/resultados.html`; `test_files/test_iteracion_8_factibilidad.py`, `test_iteracion_7_inicio.py`; `test_files/revision_navegador.py` (una página más).
- **Qué hace:** la lista de proyectos se filtra por «Se puede armar», «Falta poco (1 o 2)» o «Falta mucho (3 o más)» componentes distintos, con lo disponible hoy, y se combina con los demás filtros. Cada fila dice además «Se puede armar» o «Faltan N componentes», si el proyecto tiene materiales por revisar.
- **Cómo cuenta:** como FAC-1, lo considerado se compara con lo disponible y lo asignado ya está reservado (cuenta como falta solo si el disponible quedó bajo 0); lo instalado no cuenta. Un proyecto sin materiales por revisar no entra en ningún grupo. Cada proyecto se evalúa por separado. A diferencia del inicio, la lista no se limita a ideas y proyectos en planificación: para eso está el filtro de estado.
- **Consultas:** dos para todos los proyectos (sus materiales y las cantidades de esos componentes), no una por proyecto; el filtro va con los demás filtros como subconsulta.
- **Revisión en navegador:** 199 páginas, 0 problemas. En escritorio, «Falta poco (1 o 2 componentes)» no cabía en la lista: las opciones se acortaron y la explicación pasó a la ayuda del campo.
- **Tests:** 554 pasan (9 nuevos); `ruff` limpio; `check --deploy` sin avisos.

### Paso 3 — Etiquetas en los componentes

- **Archivos:** `core/formularios.py` (`ConEtiquetas`, `separar_etiquetas`, `MAXIMO_ETIQUETAS`, `LARGO_ETIQUETA`: antes en `proyectos/formularios.py`, ahora comunes), `proyectos/formularios.py` (usa `ConEtiquetas`), `inventario/models.py` (`Componente.etiquetas`), migración `inventario/0009`, `inventario/formularios.py`, `inventario/filtros.py` (filtro por etiqueta, etiquetas precargadas), `inventario/views.py` (ficha y CSV), `core/busqueda.py`; plantillas `parciales/etiquetas.html` (antes en `proyectos/parciales/`), `inventario/{editar,componente,lista}.html`, `inventario/parciales/resultados.html`, `proyectos/proyecto.html`, `proyectos/parciales/resultados.html`; `test_files/test_iteracion_8_etiquetas.py`, `test_iteracion_4_proyectos.py`, `test_iteracion_7_csv.py`; `test_files/revision_navegador.py` (el ESP32 con «wifi» y «bajo consumo»).
- **Qué hace:** el formulario del componente tiene «Etiquetas», separadas por comas, como los proyectos y con las mismas etiquetas: «WiFi» reusa «wifi» si ya existe. Se ven en la ficha (bajo la categoría) y en la lista del inventario (bajo el resumen); el inventario se filtra por etiqueta (solo ofrece las que tienen componentes); el CSV tiene la columna «Etiquetas»; la búsqueda global encuentra por etiqueta componentes **y proyectos**.
- **Búsqueda:** por etiqueta va como subconsulta, para que un componente con «wifi» y «wifi 6» no salga dos veces (test).
- **Revisión en navegador:** 199 páginas, 0 problemas. Con el quinto filtro, los del inventario quedaban en dos filas con un hueco: en pantallas anchas ahora van en una.
- **Tests:** 560 pasan (6 nuevos); `ruff` limpio; migración aplicada en la base real; `check --deploy` sin avisos.

### Paso 4 — Costo estimado de un proyecto

- **Archivos:** `proyectos/costos.py` (nuevo: `precios`, `precio_efectivo`, `costo`, `semestre`), `proyectos/views.py` (Materiales y Resumen), plantillas `proyectos/materiales.html`, `proyectos/proyecto.html` y `proyectos/parciales/costo_total.html` (nueva); `test_files/test_iteracion_8_costo.py`, `test_iteracion_4_proyectos.py` (el Resumen hace dos consultas más).
- **Qué hace:** en Materiales, cada material muestra su costo (y el precio por unidad y su semestre), y debajo de la tabla, «Costo estimado» con el total, el desglose en instalado, reservado y considerado, y de qué semestres son los precios. En el Resumen, el total con un enlace al detalle. En el celular la columna de costo se oculta: el total sigue debajo.
- **El precio:** la última compra no cancelada del componente. Con lo pagado en pesos anotado, cada línea recibe su parte de ese total (incluye envío, impuestos y el cambio del dólar); sin él, en pesos se reparten el envío y los impuestos del pedido, y en dólares no hay precio («comprado en dólares, sin lo pagado en pesos»). Lo que nunca se compró dice «sin compras registradas». Ninguno de los dos se suma, y el total dice cuántos quedaron sin precio.
- **Inflación:** no se ajusta. Cada precio dice su semestre («2.º semestre 2026») y el total, el rango («precios del 1.er semestre 2024 al 2.º semestre 2026»). Así se ve qué tan viejo es un precio sin hacer cuentas.
- **Redondeo:** al peso por unidad, y el subtotal con ese precio: «$ 9 c/u» por 4 da «$ 36», como se lee (la primera versión mostraba «$ 37»).
- **Consultas:** una sola para los precios de todos los materiales.
- **Revisión en navegador:** 199 páginas, 0 problemas; capturas revisadas (Materiales en oscuro y en el celular, Resumen en claro).
- **Tests:** 568 pasan (7 nuevos); `ruff` limpio; `check --deploy` sin avisos.

### Paso 5 — Citas en la bitácora

- **Archivos:** `proyectos/models.py` (`EntradaBitacora.componentes`, `.objetivos`, `.tareas`), migración `proyectos/0003`, `proyectos/formularios.py` (`FormularioEntrada` con las citas del proyecto), `proyectos/views.py` (la entrada y la pestaña Objetivos traen las citas), `inventario/views.py` (la ficha trae las entradas que citan el componente), `core/formularios.py` (casillas con la clase de Bootstrap); plantillas `parciales/casillas.html` (nueva: un grupo de casillas con su leyenda), `proyectos/parciales/citado_en.html` (nueva), `proyectos/{editar_entrada,entrada,objetivos}.html`, `proyectos/parciales/{tarea,proyectos_de_componente}.html`; `test_files/test_iteracion_8_citas.py`; `test_files/revision_navegador.py` (la entrada del error cita el ESP32, un objetivo y una tarea).
- **Qué hace:** la entrada completa tiene «Lo que cita», con casillas para los componentes de los materiales, los objetivos y las tareas del proyecto. La entrada muestra «Cita» con enlaces (a la ficha, o al objetivo o la tarea dentro de su pestaña). La ficha del componente muestra «En la bitácora» con las entradas que lo citan, de cualquier proyecto; cada objetivo y tarea, «En la bitácora: …».
- **Seguridad:** el formulario solo ofrece lo del mismo proyecto, y lo ajeno no se acepta aunque se envíe a mano (test). Un componente citado sigue apareciendo aunque ya no sea material. Sin nada que citar, la sección no aparece.
- **Accesibilidad:** cada grupo de casillas es un `fieldset` con su leyenda dentro del grupo «Lo que cita»; cada tarea tiene un `id` para llegar a ella desde la cita.
- **Revisión en navegador:** 199 páginas, 0 problemas; capturas revisadas (el formulario en oscuro, la entrada en claro).
- **Tests:** 577 pasan (7 nuevos); `ruff` limpio; migración aplicada en la base real; `check --deploy` sin avisos.

### Paso 6 — Diagramas Mermaid

- **Archivos:** `core/textos.py` (extensión `Diagramas`: aparta los bloques ```mermaid antes de colorear el código; nh3 solo acepta la clase `diagrama` en `pre`), `core/views.py` y `core/urls.py` (`marco_diagramas`, con su propia CSP), `templates/core/marco_diagramas.html`, `static/js/diagramas.js` (página) y `static/js/diagramas_marco.js` (marco), `static/css/bodega.css`, `templates/base_comun.html` y `templates/base.html`; `static/vendor/mermaid/` (12.4.1, verificado por SHA-512 con `test_files/descargar_vendor.py`, cuyo límite de tamaño sube a 40 MB) y `static/vendor/VERSIONES.md`; `test_files/test_iteracion_8_diagramas.py`; `test_files/revision_navegador.py` (la entrada «Primer riego automático» trae un diagrama, y la revisión espera a que se dibuje).
- **Qué hace:** un bloque ```mermaid en cualquier Markdown (descripciones, explicaciones, bitácora) se ve como diagrama, en el tema claro u oscuro, con su código debajo en «Código del diagrama». Si tiene `accTitle:`, ese es su texto alternativo.
- **Seguridad:** las páginas siguen sin estilos en línea; solo el marco los permite, y solo lo puede contener Bodega. El marco acepta mensajes solo de su página y responde solo a ella. Mermaid dibuja con `securityLevel: 'strict'` y el SVG se muestra como imagen, que no ejecuta scripts. El código llega escapado: `<script>` dentro de un diagrama es texto (test).
- **Accesibilidad:** el diagrama se muestra a su tamaño, con letra de 16 px; si es más ancho que la columna, el recuadro se desplaza de lado y recibe el foco (tiene nombre: el texto alternativo). Sin JavaScript se lee el código.
- **Problemas encontrados:** codehilite perdía el lenguaje (Pygments no conoce Mermaid), y la marca del bloque apartado se borraba si la extensión corría antes de `normalize_whitespace`. Achicado a la columna, el diagrama quedaba con letra de unos 10 px.
- **Revisión en navegador:** 204 páginas, 0 problemas; capturas revisadas (claro, oscuro, celular). En una pasada apareció una vez «no aparece el resumen de errores» en el pedido con errores, sin relación con este paso; en la siguiente, no.
- **Tests:** 588 pasan (10 nuevos); `ruff` limpio; `check --deploy` sin avisos.

### Paso 7 — Cierre

- **Verificación de punta a punta** con la imagen tal como queda: 588 tests, `ruff` (estilo y formato) limpio, sin migraciones pendientes (todas aplicadas en la base real), `check --deploy` sin avisos y contenedores sanos. Desde la IP del WiFi, el inicio, el ajuste de una existencia, una entrada de bitácora y el marco de los diagramas piden sesión; Mermaid y `diagramas.js` se sirven como estáticos. Revisión en navegador sin problemas: 204 páginas en tres modos, el recorrido sin JavaScript y el artículo exportado.
- **Lectura de seguridad de la iteración:** los ajustes corren en una transacción con la existencia bloqueada y no dejan sacar más de lo que hay; las etiquetas se limitan en cantidad y largo; las citas solo aceptan lo del mismo proyecto aunque se envíe otra cosa a mano; los costos solo se ven con sesión y no salen en el artículo exportado. La única excepción a la CSP estricta es el marco de los diagramas (D-041): solo lo puede contener Bodega, solo habla con su página y no muestra nada propio.
- **Requisitos:** COM-8 (costo unitario efectivo) quedó a medias sin buscarlo: el costo de un proyecto ya lo calcula, pero no se muestra en el pedido ni en la ficha.
- **Documentos:** PRD (§12 y §13: INV-5, FAC-2, CAT-4, PRY-6, BIT-4 y DOC-4 hechos; COM-8 parcial), HISTORIAL, README y este documento.

## Resultado de la iteración

Lo registrado **puede seguir siendo cierto**: cada pieza que se pierde, se quema o se regala se descuenta desde la ficha, con su motivo y una nota, y queda en la lista de ajustes. La lista de proyectos dice **cuáles se pueden armar** con lo disponible y a cuáles les falta poco. Los componentes tienen **etiquetas**, las mismas de los proyectos, para filtrar, buscar y exportar. Cada proyecto muestra su **costo estimado**, con la última compra de cada componente (envío e impuestos incluidos) y el semestre de cada precio, sin ajustar por inflación. Una entrada de bitácora **cita** componentes, objetivos y tareas, y lo citado muestra las entradas que lo citan. Y el Markdown dibuja **diagramas Mermaid**, sin aflojar la CSP de las páginas. Quedaron como piezas comunes `inventario.servicios.ajustar`, `proyectos.servicios.cuanto_falta`, `proyectos/costos.py`, `core.formularios.ConEtiquetas` y `parciales/casillas.html`.

Por decisión del usuario (D-036), no hay respaldos automáticos (sigue documentado cómo hacerlos a mano en `OPERACION.md`), los proyectos no se desmontan y las compras no se califican.

Conviene saber: el costo usa el último precio pagado; un componente que nunca se compró aparece como «sin precio» y el total lo avisa. Los diagramas se dibujan con los colores de Mermaid (neutro y oscuro), no con la paleta de Bodega. Un diagrama ancho se desplaza de lado en vez de achicarse, para que la letra se lea. Y en una pasada de la revisión en navegador apareció una sola vez «no aparece el resumen de errores» en el pedido con errores; no se repitió en las pasadas siguientes, y conviene mirarlo si vuelve.

## Propuesta para la iteración siguiente

Solo queda un requisito de prioridad media (DOC-7); el resto es deseable. Se propone:

**Iteración 9 — Ver y reutilizar:** sacarle más provecho a lo que ya está guardado.

- **Galería** de imágenes por proyecto y por componente (DOC-7): todas las fotos juntas, incluidas las de la bitácora, con su descripción y a pantalla completa.
- **Equivalentes** (CAT-8) y su uso en la factibilidad (FAC-4): que un clon cuente al ver si un proyecto se puede armar.
- **Duplicar un proyecto** (PRY-10) como punto de partida de otro, y **proyectos relacionados** (PRY-9).
- **Etiqueta con código QR** para cada caja o compartimento (INV-9), que lleva a lo que contiene.
- **Costo unitario efectivo** visible en el pedido y en la ficha del componente (COM-8, ya calculado).

Preguntas para el usuario antes de empezar:

1. **Galería:** ¿en una pestaña propia del proyecto o en la pestaña Archivos? ¿Las fotos de la bitácora entran?
2. **Equivalentes:** ¿la relación va en los dos sentidos (A reemplaza a B y B a A) o puede ser de un solo sentido (un original reemplaza a un clon, pero no al revés)?
3. **Duplicar un proyecto:** ¿qué se copia? Se propone copiar la descripción, los objetivos, las tareas (sin terminar) y los materiales (como «por revisar», sin reservar), sin la bitácora ni los archivos.
4. **QR:** ¿con qué se imprimen? Por ejemplo, una hoja A4 con varias etiquetas, o una impresora de etiquetas de un ancho fijo.

Ideas para más adelante, sin iteración asignada:

- **Un datasheet para varios componentes** (DOC-8), sin subirlo dos veces.
- **Registrar la publicación** de un artículo (BLG-5).
- Diagramas con los colores de la paleta de Bodega.
