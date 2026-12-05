# Iteración 3 — Pedidos y lista "por comprar"

| | |
|---|---|
| **Estado** | Cerrada (2026-12-05 – 2026-12-05) |
| **Decisiones** | D-019, D-020, D-021 |

## Objetivo

Registrar **qué se compró, dónde, cuándo y a qué precio**, sumar lo recibido al inventario sin contarlo a mano, y anotar **qué falta comprar**.

## Pedido y evaluación

| N° | Pedido | Qué había | Dificultad |
|---|---|---|---|
| P1 | Tiendas, pedidos y sus líneas, con moneda original y CLP pagado (COM-1…3, COM-9) | Nada: "Pedidos" era una sección provisional | Media: formulario con líneas, como el de componentes |
| P2 | Recibir un pedido y sumarlo al inventario (COM-4) | Existencias cargadas a mano | Media: transacción, recepción parcial, sin doble conteo |
| P3 | Ver las compras en la ficha del componente (COM-5) y guardar el comprobante (COM-7) | Ficha y adjuntos (iteración 2) | Baja: reutiliza la parcial de adjuntos |
| P4 | Lista "por comprar", que se convierte en pedido (D-019) | Nada | Media |

## Decisiones del usuario

Respuestas a las preguntas del cierre de la iteración 2: "con tus propuestas".

1. **Tiendas iniciales:** AliExpress, Amazon y Mercado Libre → D-020.
2. **Formulario de pedidos:** como el de componentes (pedido arriba, líneas abajo) → D-020.
3. **Monedas:** CLP y USD → D-020.
4. **Pedidos antiguos:** sin importación; se cargan en el formulario → D-020.
5. **"Por comprar":** adelantada a esta iteración → D-019.

## Diseño

### Modelos (app `compras`)

| Modelo | Campos | Notas |
|---|---|---|
| `Tienda` | nombre (único), sitio web | En el admin (COM-1). Tres iniciales por migración |
| `Pedido` | tienda, vendedor, número de orden, fecha de compra, fecha de recepción, estado, moneda, envío, impuestos, total pagado en CLP, nota | Estados: pedido, en camino, recibido, con problema, cancelado. "Recibido" solo por la acción de recibir (D-021) |
| `LineaPedido` | pedido, componente, cantidad, precio unitario, enlace del producto, variante, nota; cantidad recibida y ubicación (las llena la recepción) | `PROTECT` sobre el componente |
| `PorComprar` | componente (único), cantidad, nota | D-019 |

COM-6 (calificar la compra) y COM-8 (costo unitario efectivo) quedan para después.

### Lo que no cambia

El inventario y su formulario. Las existencias que suma una recepción son filas comunes (estado "nuevo"), editables como cualquier otra.

## Plan por pasos

| Paso | Contenido | Estado |
|---|---|---|
| 1 | App `compras`: modelos, tiendas iniciales, admin, auditoría | Hecho |
| 2 | Pedidos: lista con filtros, ficha y formulario con líneas | Hecho |
| 3 | Recibir pedido; compras en la ficha del componente; adjuntos en pedidos | Hecho |
| 4 | Lista "por comprar": agregar desde la ficha, verla y armar un pedido con ella | Hecho |
| 5 | Revisión en navegador, documentación y cierre | Hecho |

## Resultado de cada paso

### Paso 1 — Modelos de compras

- **Archivos:** app `compras` (`models.py`, `admin.py`, `apps.py`, migraciones `0001` y `0002_tiendas_iniciales`); `core/settings.py` (app y auditoría de sus cuatro modelos); `test_files/test_iteracion_3_modelos.py`.
- **Modelos:** `Tienda`, `Pedido`, `LineaPedido` y `PorComprar`, como en el diseño. Montos no negativos; cantidades desde 1; enlace del producto solo `http`/`https` (`CampoURL`). `PROTECT` sobre componentes y tiendas; las líneas se borran con su pedido.
- **D-021 desde el modelo:** `ESTADOS_ELEGIBLES` excluye "recibido" (los formularios del paso 2 lo usan) y el admin muestra el estado sin dejar cambiarlo.
- **Tiendas iniciales** por migración de datos, con reversa que solo borra las que no tienen pedidos. Aplicadas en la base real: AliExpress, Amazon y Mercado Libre.
- **Lo que encontró la verificación:** `Pedido.migas()` y `get_absolute_url()` necesitan las rutas `compras:`, que llegan con las pantallas; su test pasó al paso 2.
- **Tests:** 218 pasan (15 nuevos); `ruff check .` limpio; revisión en navegador sin problemas (sin pantallas nuevas en este paso).

### Paso 2 — Pantallas de pedidos

- **Archivos:** `compras/` (`filtros.py`, `formularios.py`, `views.py`, `urls.py`, `templatetags/compras.py`); `core/filas.py` y `core/formatos/es/formats.py` (nuevos); `core/menu.py` ("Pedidos" deja de ser provisional), `core/urls.py`, `core/settings.py` (`FORMAT_MODULE_PATH`); `inventario/formularios.py` e `inventario/views.py` (usan `core/filas.py`); plantillas `compras/…`, `parciales/filas.html`, `botones_guardar.html`, `total.html`, `lista_htmx.html` (las de inventario `parciales/total.html` y `parciales/lista.html` se borraron) e `inventario/editar.html`; `test_files/test_iteracion_3_pedidos.py` y `revision_navegador.py`.
- **Sin duplicar:** el formulario con filas del inventario (validar todo, guardar en una transacción, "seguir editando", secciones con avisos) pasó a `core/filas.py` y a dos parciales, y lo usan componentes y pedidos. Lo mismo con el total y la respuesta HTMX de las listas. Los tests del inventario siguieron pasando sin cambios.
- **Lista:** búsqueda por número de orden, vendedor, nota o componente (con subconsulta, para no duplicar pedidos ni sumas); filtros por estado (incluido "Por recibir") y tienda; total calculado en la consulta; HTMX y paginación como el inventario.
- **Ficha:** datos, líneas con enlace al componente y a la tienda, subtotal, envío, impuestos, total y lo pagado en pesos.
- **Formulario:** datos, montos y líneas (componente activo, cantidad, precio, variante, enlace, nota). "Recibido" no se ofrece (D-021); un pedido recibido solo cambia sus datos y muestra sus líneas fijas.
- **Montos:** filtro `dinero`: «$ 6.700», «US$ 6,70». Los dólares siempre llevan centavos; los pesos, solo si el monto los tiene. Separador de miles chileno.
- **Lo que encontró la verificación:** `ESTADOS_ELEGIBLES` tenía valores sueltos y no pares (valor, nombre): el formulario fallaba. Con `LANGUAGE_CODE = 'es'`, Django separa los miles con un espacio: se agregó el formato chileno. En las capturas: «US$ 1» en vez de «US$ 1,00», «dólares (usd)» en minúsculas, y en el celular el símbolo y la cifra quedaban en líneas distintas (ahora van con un espacio sin corte).
- **Tests:** 258 pasan (40 nuevos, incluido el de las rutas que quedó del paso 1); `ruff check .` limpio; `check --deploy` sin avisos; revisión en navegador sin problemas (75 páginas en tres modos, el pedido con errores y un pedido creado sin JavaScript).

### Paso 3 — Recibir pedidos, compras en la ficha y adjuntos de pedidos

- **Archivos:** `compras/servicios.py` (nuevo), `compras/formularios.py` (recepción), `compras/views.py` (`recibir_pedido`, `agregar_adjunto`; la ficha trae los adjuntos), `compras/urls.py`; `archivos/models.py` (dueño `pedido`, tipos "comprobante" y "captura del producto"), `archivos/views.py`, `archivos/admin.py`, migración `archivos.0002`; `inventario/views.py` (la ficha trae las compras); plantillas `compras/recibir.html`, `compras/pedido.html`, `compras/parciales/lineas.html`, `compras/parciales/compras_de_componente.html`, `inventario/componente.html`; `test_files/test_iteracion_3_recepcion.py` y `revision_navegador.py`.
- **Recibir (COM-4, D-021):** fecha de recepción y, por línea, cuántas llegaron (de 0 a lo pedido) y dónde se guardan (obligatorio si llegó alguna). Propone recibir todo y guardar donde ya hay unidades disponibles de ese componente, la ubicación con más. Todo o nada; el resumen de errores enlaza a cada línea. `servicios.recibir()` bloquea el pedido, vuelve a revisar su estado, suma a la existencia "nuevo" de esa ubicación (o la crea), anota lo recibido en la línea y deja el pedido "recibido". Un pedido sin líneas, cancelado o ya recibido no se recibe.
- **Compras en la ficha del componente (COM-5):** pedido (enlazado), variante, vendedor, cantidad, precio unitario en su moneda y enlace "En la tienda" para volver a comprarlo.
- **Adjuntos en pedidos (COM-7):** siguiendo el camino de ARQUITECTURA.md: clave foránea `pedido` en `Adjunto`, la restricción "exactamente un dueño" con dos dueños, `Pedido.migas()`, la ruta y la parcial en la ficha del pedido. Editar y quitar vuelven al pedido.
- **Lo que encontró la revisión:** la ubicación propuesta para el ESP32-C3 era la de su unidad **dañada** (la primera del árbol), no la de las nuevas: ahora se prefieren las disponibles y, entre ellas, la que tiene más. En el celular, la columna "Recibidas" apretaba la tabla y cortaba las palabras; lo recibido pasó bajo el nombre del componente.
- **Base real:** migración `archivos.0002` aplicada.
- **Tests:** 278 pasan (20 nuevos), entre ellos que una segunda recepción, con una copia vieja del pedido, no suma; `ruff check .` limpio; `check --deploy` sin avisos; revisión en navegador sin problemas (81 páginas en tres modos y un pedido recibido sin JavaScript).

### Paso 4 — Lista "por comprar"

- **Archivos:** `compras/views.py` (`por_comprar`, `anotar_por_comprar`, `quitar_por_comprar`; `editar` arma pedidos desde la lista), `compras/urls_por_comprar.py` (nuevo), `compras/formularios.py` (`FormularioPorComprar`), `core/filas.py` (filas iniciales), `core/urls.py`, `core/menu.py` ("Por comprar", antes de "Pedidos"), `inventario/views.py`; plantillas `compras/por_comprar.html`, `compras/anotar_por_comprar.html`, `compras/editar.html`, `inventario/componente.html`; `test_files/test_iteracion_3_por_comprar.py` y `revision_navegador.py`.
- **Anotar:** en la ficha del componente, "Anotar por comprar" (o "Por comprar: N" si ya está, que la cambia): cantidad y nota. Una fila por componente.
- **Lista** en `/por-comprar/`, con su entrada en el menú: componente, nota, cantidad, disponible hoy y la última compra con enlace (tienda y precio). Editar y quitar por fila.
- **Armar pedido:** se marcan las filas (vienen marcadas) y el pedido nuevo se abre con una línea por cada una: componente, cantidad, y el enlace y la variante de su última compra. El precio va **vacío**: es obligatorio, así que no se guarda un pedido con precio 0 por olvido. Al guardar, los que quedaron en el pedido salen de la lista en la misma transacción; si se quitó una línea, ese componente sigue en la lista. Un pedido con errores no saca nada y conserva lo elegido.
- **Lo que encontró la revisión:** las líneas propuestas traían precio 0, válido, y un olvido daba un pedido con total 0: ahora va vacío. En el celular, "Quitar" (un botón) quedaba corrido respecto de "Editar" (un enlace).
- **Tests:** 294 pasan (16 nuevos); `ruff check .` limpio; `check --deploy` sin avisos; revisión en navegador sin problemas (90 páginas en tres modos y un pedido armado desde la lista sin JavaScript).

### Paso 5 — Cierre

- **Verificación de punta a punta** con la imagen tal como queda: 294 tests, `ruff` (estilo y formato) limpio, sin migraciones pendientes, `check --deploy` sin avisos, contenedores sanos. Desde la IP del WiFi, `/pedidos/`, `/por-comprar/` y los adjuntos piden sesión; `/media/` no existe. Revisión en navegador sin problemas (90 páginas en tres modos y el recorrido sin JavaScript: crear un pedido, recibirlo, armar uno desde "por comprar").
- **Documentos:** PRD (§12 y §13: COM-1…5, COM-7 y COM-9 hechos; FAC-6 parcial con la lista manual; DOC-1 suma pedidos), HISTORIAL, README y este documento.

## Resultado de la iteración

Bodega ya responde **"¿qué me falta comprar?"** (la lista "por comprar") y **"¿dónde lo compré y a qué precio?"** (pedidos y la sección "Compras" de cada componente). Recibir un pedido suma al inventario línea por línea, sin contar dos veces, y propone guardar lo nuevo junto a lo que ya hay. Quedaron como piezas comunes los formularios con filas (`core/filas.py`, con filas propuestas), las parciales de listas y el formato chileno de montos.

## Propuesta para la iteración siguiente

**Iteración 4 — Proyectos** (PRD §12): ficha del proyecto en pestañas (resumen, objetivos y tareas, materiales, archivos), estado **sin fechas límite** (solo se registra cuándo cambió), objetivos y tareas ordenables, **lista de materiales** (considerado, asignado, instalado), **factibilidad** ("¿se puede armar con lo que tengo? si no, ¿qué falta?"), en qué proyectos se usa cada componente, **cantidad mínima** por componente y la **lista de compras calculada**, que junta lo que falta para los proyectos, lo que está bajo su mínimo y la lista "por comprar". Requisitos PRY-1…5, PRY-7, FAC-1, FAC-5, FAC-6, INV-7.

Es la iteración más grande; se propone hacerla en este orden, para que lo más útil llegue antes: (1) modelos; (2) lista y ficha con pestañas; (3) objetivos y tareas; (4) materiales, factibilidad y "en qué proyectos se usa"; (5) cantidad mínima y lista de compras calculada con exportación; (6) cierre.

Preguntas para el usuario antes de empezar:

1. **Asignado e instalado** (D-002 dice que solo *instalado* descuenta del inventario). Se propone: *asignado* **reserva**: sigue en su caja, pero deja de contar como disponible (así no se "presta" a otro proyecto); *instalado* **descuenta**: se resta de las existencias, eligiendo de qué ubicación sale. ¿Te sirve?
2. **Portada del proyecto:** se propone elegir una de las fotos adjuntas del proyecto, en vez de un campo aparte. ¿Bien?
3. **Exportar la lista de compras** (FAC-6): se propone **CSV** que Excel abre directo (con `;` y tildes correctas), sin dependencias nuevas. ¿O necesitas un `.xlsx` de verdad?
4. **¿Tienes proyectos en mente para probar?** Uno o dos reales (por ejemplo, "riego automático con ESP32") sirven para revisar las pantallas con datos de verdad.

Ideas para más adelante, sin iteración asignada:

- **Respaldo automático** semanal con un `systemd timer` (OPE-1 está parcial). Con pedidos y comprobantes, los datos valen cada vez más.
- **Calificar compras** (COM-6) y **costo unitario efectivo** (COM-8), que reparte el envío y los impuestos entre las líneas.
- **Etiquetas QR** para las cajas (INV-9).
