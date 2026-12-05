# Iteración 7 — Paleta y encontrar

| | |
|---|---|
| **Estado** | Cerrada el 2026-12-05 |
| **Decisiones** | D-033, D-034, D-035 |

## Objetivo

Que los temas claro y oscuro tengan los colores que eligió el usuario y que todo se **encuentre**: una búsqueda global desde el menú, un inicio con lo importante del día y el inventario exportable a Excel.

## Pedido y evaluación

| N° | Pedido | Qué había | Dificultad |
|---|---|---|---|
| P1 | Tema claro con una paleta de un libro japonés de colores: amarillo pálido, durazno, café y azul petróleo | Los colores de Bootstrap; el código en `xcode` (D-031) | Media: ajustar los tonos para AA sin cambiar el tema oscuro |
| P2 | Búsqueda global sin tildes, con adjuntos y especificaciones (BUS-1, BUS-3) | Búsqueda por lista, que distingue tildes | Media: `unaccent` en PostgreSQL |
| P3 | Inicio útil (BUS-2) | Un inicio con accesos y la descarga de la base | Media: reúne consultas que ya existen |
| P4 | Inventario en CSV con los filtros de la pantalla (INV-8, SEG-5) | El CSV para Excel de la lista de compras (D-024) | Baja |
| P5 | Tema oscuro sobrio, con una paleta elegida de otra imagen del mismo libro | Los colores oscuros de Bootstrap; el código en `monokai` | Media, como P1 |

## Decisiones del usuario

1. **Paleta del tema claro:** toda la interfaz, el durazno como fondo con texto oscuro, y los tonos a criterio mientras cumplan AA → D-032 (reemplaza a D-031), que después pasó a D-034.
2. **Buscar sin importar tildes**, también en las listas → D-033.
3. **La búsqueda global incluye títulos de adjuntos y especificaciones** → D-033.
4. **CSV del inventario: una fila por componente**, con una columna de ubicaciones → D-033.
5. **Paleta del tema oscuro, sobria,** elegida entre las de una imagen del mismo libro → D-034 (reemplaza a D-032).
6. **Menú de hamburguesa en el celular:** sí, con `<details>` sin JavaScript y la sección actual en el botón, dentro del paso 4 → D-035.

## Plan por pasos

| Paso | Contenido | Estado |
|---|---|---|
| 1 | Tema claro con la paleta del usuario (interfaz y código) | Hecho |
| 2 | Tema oscuro con su paleta; búsqueda sin tildes en las listas | Hecho |
| 3 | Búsqueda global desde el menú, con adjuntos y especificaciones (BUS-1, BUS-3) | Hecho |
| 4 | Inicio: proyectos en curso, últimas entradas, pedidos en camino, bajo su mínimo y proyectos que se pueden armar (BUS-2); menú plegable en el celular (D-035) | Hecho |
| 5 | Inventario en CSV con los filtros de la pantalla (INV-8) | Hecho |
| 6 | Revisión en navegador, documentación y cierre | Hecho |

## Resultado de cada paso

### Paso 1 — Paleta del tema claro

- **Archivos:** `static/css/paleta.css` (nuevo), `templates/base_comun.html`, `core/textos.py` (`EstiloClaro`), `static/css/codigo.css` (regenerado), `static/css/bodega.css`; `test_files/test_iteracion_6_codigo.py` (el test de contraste acepta un estilo propio).
- **Colores** (de la imagen del usuario: #F5F5B8, #D99E73, #5E4017, #1B3644): fondo crema #FCFCEA (el amarillo aclarado); barra del menú, tarjetas y bloques de código en amarillo; texto, botón principal, sección actual del menú e insignias «primarias» en azul petróleo; enlaces en café; la pestaña actual y el paso del mouse en durazno claro con texto azul; una línea durazno bajo la barra del menú. Contrastes: texto 12:1, enlaces 9:1, texto secundario 6,6:1, azul sobre durazno 5,5:1, bordes de los campos 3,7:1 (WCAG 1.4.11; los de Bootstrap no llegaban).
- **Ajustes que pidió axe:** el rojo de los errores de formulario (#DC3545) y el rosado del código en línea no llegaban a 4,5:1 sobre crema: rojo #B02A37 y código en terracota #8A4A1E.
- **Código coloreado:** un estilo de Pygments propio con la paleta (palabras clave en café, funciones y tipos en azul, textos en terracota, comentarios en café grisáceo), todos sobre 4,5:1; el test de contraste lo revisa como a `monokai`.
- **Sin cambios:** el tema oscuro, y el artículo exportado salvo los colores de su código.
- **Revisión en navegador:** 182 páginas, 0 problemas; capturas revisadas (bitácora, inventario y un formulario con errores en celular).
- **Tests:** 488 pasan; `ruff` limpio; `check --deploy` sin avisos; sin migraciones.

### Paso 2 — Tema oscuro y búsqueda sin tildes

- **Archivos:** `static/css/paleta.css` (sección del tema oscuro), `core/textos.py` (`EstiloOscuro`, en vez de `monokai`), `static/css/codigo.css` (regenerado); `core/settings.py` (`django.contrib.postgres`), `core/migrations/0002_unaccent.py` (esqueleto de `makemigrations --empty` con `UnaccentExtension`), `core/listas.py` (`contiene`), `inventario/filtros.py`, `compras/filtros.py`, `proyectos/filtros.py`; `test_files/test_iteracion_7_tildes.py`.
- **Tema oscuro** (paleta de la fila 7, columna 3 de la imagen: #B85E00, #F59994, #C0B490, #0D2B52): fondo azul marino oscuro #0E1A2B y barras #152640; texto beige claro #E8E0C9 (13:1); texto secundario #ADA184 (5,9:1 sobre las barras); enlaces, botón principal, sección actual del menú, página actual e insignias «primarias» en salmón, con texto azul marino encima (8:1); la pestaña actual en un azul algo más claro con borde naranja; una línea naranja bajo la barra del menú. El naranja quemado no llega a 4,5:1 con ningún texto, claro u oscuro: queda solo en detalles. `text-bg-primary` de Bootstrap pone texto blanco; en este tema, azul marino.
- **Código en el tema oscuro:** estilo propio (palabras clave en salmón, funciones y tipos en celeste grisáceo, textos en naranja aclarado, números en dorado, comentarios en beige), todos sobre 4,5:1; el test de contraste lo revisa.
- **Búsqueda sin tildes (D-033):** las listas de inventario, pedidos, proyectos y bitácora encuentran «Módulo relé» con «modulo rele» (y al revés). Una sola función, `core.listas.contiene(texto, *campos)`, arma la condición con `unaccent` de PostgreSQL; la extensión la crea la migración `core.0002` (es una extensión «trusted»: no necesita superusuario). Aplicada en la base real: «electronica» encuentra «Electrónica».
- **Revisión en navegador:** 182 páginas, 0 problemas; capturas revisadas en el tema oscuro (bitácora, inventario y un formulario con errores).
- **Tests:** 496 pasan (8 nuevos); `ruff` limpio; `check --deploy` sin avisos; migración aplicada.

### Paso 3 — Búsqueda global

- **Archivos:** `core/busqueda.py` (nuevo), `core/views.py` (`buscar`), `core/urls.py` (`/buscar/`), `core/menu.py` (sección «Buscar»), `templates/core/buscar.html`, `templates/base.html` y `static/css/bodega.css` (espaciado del menú); `test_files/test_iteracion_7_buscar.py`; `test_files/revision_navegador.py` (3 páginas más).
- **Qué hace:** `/buscar/?q=…`, desde el menú, busca sin tildes ni mayúsculas en componentes (nombre, modelo, fabricante, resumen, explicación y notas; los inactivos al final), especificaciones (BUS-3: «3,3 V», «3,3v» o «voltaje de operacion»), proyectos, bitácora, pedidos (número, vendedor, nota, tienda o un componente de sus líneas) y archivos (título y texto alternativo; el resultado lleva a la sección de archivos de su dueño). Agrupado por tipo, hasta 10 por grupo, con aviso si hay más; desde 2 letras. Una consulta por grupo.
- **Por qué una página y no un buscador en la barra:** con ocho secciones, un campo en la barra no cabía en una línea a 1280 px. La página funciona sin JavaScript, enfoca el campo al abrirla vacía, y el texto queda en la URL (se puede guardar o compartir el enlace). Para caber, el relleno del menú bajó a 0,4 rem.
- **Accesibilidad:** formulario con `role="search"` y su nombre, el total en una región `status`, un `h2` por grupo enlazado a su sección.
- **Revisión en navegador:** 191 páginas, 0 problemas; capturas revisadas (claro con resultados, oscuro sin resultados, celular).
- **Tests:** 512 pasan (16 nuevos), incluido el texto hostil escapado y el número de consultas; `ruff` limpio; `check --deploy` sin avisos.

### Paso 4 — Inicio y menú plegable en el celular

- **Archivos:** `core/inicio.py` (nuevo), `core/views.py` (`inicio`), `templates/core/inicio.html`; `proyectos/servicios.py` (`armables`; `factibilidad` comparte con ella `_necesita`); `templates/parciales/menu.html` (nuevo), `templates/base.html`, `static/css/bodega.css` (`.menu-movil`); `test_files/test_iteracion_7_inicio.py`; `test_iteracion_0_base.py` y `test_iteracion_3_por_comprar.py` (el menú aparece dos veces); `test_files/revision_navegador.py` (abre el menú en el celular).
- **Inicio (BUS-2):** proyectos en curso, «se pueden armar ahora», últimas entradas de la bitácora, pedidos por recibir (pedido, en camino o con problema; los más antiguos primero) y componentes bajo su mínimo, hasta 5 cada uno, con un enlace a la lista completa ya filtrada. Conserva «Descargar la base». La lista de secciones se fue: repetía el menú.
- **Se pueden armar ahora:** ideas y proyectos en planificación (FAC-1) con al menos un material, cuyos materiales considerados caben en lo disponible y cuyo material reservado sigue en buen estado. Cada proyecto se evalúa por separado: dos pueden competir por las mismas piezas (se avisa en la página). En dos consultas para todos, no una por proyecto. Enlaza a la pestaña Materiales.
- **Menú plegable (D-035):** bajo 768 px, la marca y los botones de tema y salir en una fila, y debajo el botón «☰ Menú: Inventario» (dice dónde está). Abierto, las secciones en columna, de 44 px de alto. Sin JavaScript.
- **Aprendido:** un `{# … #}` de varias líneas no es comentario en Django, se muestra como texto; para eso está `{% comment %}`. Un test revisa que el inicio no muestre `{#` ni `{%`.
- **«Saltar al contenido»:** con el foco flota sobre el encabezado y en el celular tapa el botón de tema, hasta el siguiente Tab. Se dejó así: aparece solo con el teclado y desaparece al mover el foco.
- **Revisión en navegador:** 192 páginas, 0 problemas; capturas revisadas (inicio en oscuro, menú abierto en el celular).
- **Tests:** 521 pasan (8 nuevos); `ruff` limpio; `check --deploy` sin avisos.

### Paso 5 — Inventario en CSV

- **Archivos:** `core/csv_excel.py` (antes `proyectos/exportar.py`: ahora lo usan dos apps, y `inventario` no puede depender de `proyectos`; suma `respuesta_csv` y `numero_decimal`), `inventario/views.py` (`lista_csv`), `inventario/urls.py` (`csv/`), `inventario/models.py` (`Existencia.donde`, el mismo texto en la lista y en el CSV), `templates/inventario/parciales/resultados.html`, `proyectos/views.py` (usa `respuesta_csv`); `test_files/test_iteracion_7_csv.py`, `test_iteracion_4_lista_de_compras.py` (importa de `core.csv_excel`); `test_files/revision_navegador.py` (descarga sin JavaScript).
- **Qué hace:** «Descargar estos N componentes (CSV para Excel)» sobre los resultados del inventario. Lleva los mismos filtros de la pantalla (también la búsqueda sin tildes), sin paginar: todos los que coinciden. Una fila por componente (D-033): componente, modelo, fabricante, categoría, resumen, disponible, reservado, total, mínimo, ubicaciones («Estante A › Caja 1: 2; Estante A: 1 (dañado)») y la dirección de su ficha.
- **Con HTMX:** el enlace vive dentro del fragmento de resultados, así que se renueva con cada filtro sin JavaScript propio (`{% querystring pagina=None %}`). Sin resultados no se ofrece.
- **Seguridad (SEG-5):** las celdas que Excel tomaría por fórmula (`=`, `+`, `-`, `@`) llevan un apóstrofo; `Cache-Control: no-store`; solo GET y con sesión. Consultas fijas, no una por fila.
- **Revisión en navegador:** 192 páginas, 0 problemas; el recorrido sin JavaScript descarga el CSV de «resistencia» y revisa que traiga las 30, no solo una página.
- **Tests:** 532 pasan (11 nuevos); `ruff` limpio; `check --deploy` sin avisos.

### Paso 6 — Cierre

- **Verificación de punta a punta** con la imagen tal como queda: 532 tests, `ruff` (estilo y formato) limpio, sin migraciones pendientes, `check --deploy` sin avisos, contenedores sanos y la extensión `unaccent` 1.1 instalada en la base real. Desde la IP del WiFi, el inicio, `/buscar/` y `/inventario/csv/` piden sesión; `paleta.css` se sirve como estático. Revisión en navegador sin problemas: 192 páginas en tres modos, el menú plegable abierto en el celular, el recorrido sin JavaScript (que ahora descarga el CSV del inventario) y el artículo exportado.
- **Lectura de seguridad de la búsqueda:** el texto se corta a 100 caracteres, viaja por GET (no cambia nada) y se escapa al mostrarse (test con `<script>`). Los comodines de SQL se toman como texto: en la base real, `%` y `__` no encuentran nada. Una consulta por grupo y hasta 10 resultados por grupo: buscar no puede pedir toda la base de una vez. Los archivos encontrados llevan a la ficha de su dueño, no al archivo, que se sigue entregando solo con sesión (DOC-5).
- **Documentos:** PRD (§12 y §13: BUS-1…3, INV-8 y SEG-5 hechos), ARQUITECTURA, HISTORIAL, README y este documento.

## Resultado de la iteración

Bodega tiene **los colores del usuario** en sus dos temas, con contraste AA medido en cada página y un estilo de código para cada uno. Todo **se encuentra**: la búsqueda global llega a componentes, especificaciones, proyectos, bitácora, pedidos y archivos sin importar tildes, y las listas también buscan sin tildes. El **inicio** cuenta qué está pasando en el taller y qué se puede armar hoy. El **inventario se descarga en CSV** con los filtros de la pantalla. En el celular, el menú se pliega y deja la pantalla al contenido. Quedaron como piezas comunes `core.listas.contiene` (buscar sin tildes), `core/csv_excel.py` (el CSV para Excel de cualquier lista), `proyectos.servicios.armables` (la factibilidad de muchos proyectos en dos consultas) y `parciales/menu.html`.

Conviene saber: «se pueden armar ahora» evalúa cada proyecto por separado, así que dos pueden aparecer aunque compitan por las mismas piezas (la página lo dice). Y la búsqueda no ordena por relevancia: dentro de cada grupo va por nombre o por fecha.

## Propuesta para la iteración siguiente

**Iteración 8 — Cuidar el inventario:** que lo registrado siga siendo cierto y que no se pierda.

- **Respaldos automáticos** (OPE-1, **imprescindible** y hoy solo documentado): la base y la carpeta de archivos, con rotación y una restauración de prueba.
- **Ajustes a mano** (INV-5): «se perdió, se quemó, se regaló» desde la ficha del componente, con su motivo, sobre el `AjusteInventario` que ya existe.
- **Devolver al inventario** lo asignado o instalado al desmontar o abandonar un proyecto (PRY-8).
- **Filtro «se puede armar ahora / falta poco / falta mucho»** en la lista de proyectos (FAC-2), con `armables` de esta iteración.
- **Calificar una compra** (COM-6) para recordar a qué vendedor no volver.

Preguntas para el usuario antes de empezar:

1. **¿Dónde quedan los respaldos?** Por ejemplo, otra carpeta del mismo disco, un disco USB o un servidor de la red. ¿Cada cuánto, y cuántos se guardan? Se propone uno diario a las 3 de la mañana, guardando 7 diarios y 4 semanales.
2. **Desmontar un proyecto:** ¿lo instalado vuelve como «usado» y lo asignado simplemente se libera? ¿Se pregunta pieza por pieza o todo de una vez?
3. **Calificar una compra:** ¿por pedido o por cada línea? Un pedido puede traer una pieza buena y otra falsa.

Ideas para más adelante, sin iteración asignada:

- **Etiquetas en los componentes** (CAT-4), como las de los proyectos.
- **Costo estimado de un proyecto** (PRY-6) con los precios de compra.
- **Diagramas Mermaid** en el Markdown (DOC-4) y la **galería** por proyecto y componente (DOC-7).
- **Citar** componentes, tareas u objetivos desde una entrada (BIT-4) y **registrar la publicación** de un artículo (BLG-5).
