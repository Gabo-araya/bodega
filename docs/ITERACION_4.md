# Iteración 4 — Proyectos, factibilidad y lista de compras

| | |
|---|---|
| **Estado** | Cerrada (2026-12-05 – 2026-12-05) |
| **Decisiones** | D-022, D-023, D-024, D-025, D-026, D-027 |

## Objetivo

Registrar los **proyectos** DIY (sin fechas límite) con sus objetivos, tareas y materiales; saber **qué se puede armar con lo que hay** y, si no, **qué falta**; y juntar en una **lista de compras calculada** lo que falta para los proyectos, lo que está bajo su cantidad mínima y la lista "por comprar".

## Pedido y evaluación

| N° | Pedido | Qué había | Dificultad |
|---|---|---|---|
| P1 | Ficha de proyecto en pestañas, estado sin plazos con su historial, etiquetas, portada (PRY-1, PRY-2, PRY-7) | "Proyectos" era una sección provisional | Media |
| P2 | Objetivos y tareas ordenables (PRY-3, PRY-4) | Nada | Media: formularios con filas (`core/filas.py`) |
| P3 | Lista de materiales con considerado, asignado e instalado (PRY-5, D-022) | Disponible = nuevas + usadas | Alta: reservas, descuento con ajuste, sumas sin duplicar |
| P4 | Factibilidad y "en qué proyectos se usa" (FAC-1, FAC-5) | Nada | Media |
| P5 | Cantidad mínima y lista de compras calculada, exportable (INV-7, FAC-6, D-024) | Lista "por comprar" manual (D-019) | Media |
| P6 | Botón para descargar la base en SQLite (pedido durante la iteración, después del paso 4) | Nada | Media: elegir qué sale de la máquina (D-027) |

## Decisiones del usuario

Respuestas a las preguntas del cierre de la iteración 3 (elegidas entre opciones):

1. **Asignado e instalado:** asignado reserva; instalado descuenta → D-022 (con tres precisiones propuestas: un proyecto abandonado no reserva, solo se asigna lo disponible, instalar deja un ajuste).
2. **Portada:** una de las fotos adjuntas del proyecto → D-023.
3. **Exportación:** CSV para Excel → D-024.
4. **Proyectos de ejemplo:** solo en la base de la revisión en navegador; la base real queda limpia.

Después del paso 4 el usuario pidió descargar la base en SQLite. Eligió: **solo datos** (sin usuarios, contraseñas, sesiones, intentos de acceso ni auditoría), **solo la base** (sin los archivos adjuntos) y **para consultarla**, no para restaurar → D-027.

## Diseño

### Modelos

| Modelo | App | Campos | Notas |
|---|---|---|---|
| `Etiqueta` | `core` | nombre (único, sin distinguir mayúsculas) | D-025 |
| `Proyecto` | `proyectos` | nombre, resumen, descripción (Markdown), estado, repositorio, etiquetas, portada | Estados: idea, en planificación, en curso, en pausa, funcionando, abandonado. **Sin fechas límite** |
| `CambioEstado` | `proyectos` | proyecto, estado anterior, estado nuevo | Lo crea el proyecto al guardar un cambio de estado; la fecha es `creado` (PRY-2) |
| `Objetivo` | `proyectos` | proyecto, texto, estado, nota del resultado, orden | Pendiente, cumplido, descartado |
| `Tarea` | `proyectos` | proyecto, objetivo (opcional, del mismo proyecto), título, detalle, estado, orden | Pendiente, en curso, hecha, descartada |
| `Material` | `proyectos` | proyecto, componente, cantidad, rol, situación, nota | Considerado, asignado, instalado (D-022) |
| `AjusteInventario` | `inventario` | componente, ubicación, estado, diferencia, motivo, material (opcional) | INV-5; lo crea la instalación |
| `Componente.cantidad_minima` | `inventario` | opcional | INV-7 |
| `Adjunto.proyecto` | `archivos` | tercer dueño posible | D-005 |

### Lo que no cambia

Inventario, pedidos y "por comprar" siguen igual, salvo que **disponible** ahora resta lo asignado (D-022).

## Plan por pasos

| Paso | Contenido | Estado |
|---|---|---|
| 1 | Modelos (proyectos, etiquetas, ajustes, cantidad mínima, adjuntos de proyecto), disponible con reservas, admin | Hecho |
| 2 | Lista de proyectos y ficha en pestañas (resumen y archivos), formulario del proyecto | Hecho |
| 3 | Objetivos y tareas | Hecho |
| 4 | Materiales: asignar, instalar (con ajuste), factibilidad, "en qué proyectos se usa" | Hecho |
| 5 | Cantidad mínima y lista de compras calculada, con exportación CSV | Hecho |
| 6 | Descargar la base en SQLite (pedido nuevo del usuario, D-027) | Hecho |
| 7 | Revisión en navegador, documentación y cierre | Hecho |

## Resultado de cada paso

### Paso 1 — Modelos

- **Archivos:** `proyectos/` (app nueva: `models.py`, `admin.py`, migración `0001`), `core/models.py` y `core/admin.py` (`Etiqueta`, migración `core.0001`), `inventario/models.py` (`con_cantidades()`, `cantidad_minima`, `AjusteInventario`; migraciones `0004` y `0005`), `inventario/admin.py`, `inventario/filtros.py`, `archivos/models.py`, `archivos/views.py`, `archivos/admin.py` (tercer dueño; migraciones `0003` y `0004`), `core/settings.py` (app y auditoría); `test_files/test_iteracion_4_modelos.py`.
- **Disponible con reservas (D-022):** `con_cantidades()` pasó de sumas con join a una subconsulta por suma: al cruzar existencias con materiales, cada suma se habría multiplicado por la cantidad de filas de la otra. Anota `total`, `en_buen_estado`, `asignado` y `disponible`. El filtro "sin disponible" incluye los negativos (una pieza asignada que después se dañó).
- **Historial de estados:** el proyecto recuerda su estado al cargarse y, al guardar un cambio, crea el `CambioEstado`, también desde el admin.
- **Migraciones:** Django partió en dos las de `inventario` y `archivos` por las referencias cruzadas con `proyectos`; se aplicaron en la base real sin problemas.
- **Tests:** 304 pasan (10 nuevos); `ruff` limpio; `check --deploy` sin avisos; revisión en navegador sin problemas (sin pantallas nuevas en este paso).

### Paso 2 — Lista, ficha en pestañas y formulario

- **Archivos:** `proyectos/views.py`, `urls.py`, `filtros.py`, `formularios.py`, `templatetags/proyectos.py` (nuevos), `proyectos/models.py` (`url_adjuntos`), `archivos/models.py` (`url_dueno` respeta `url_adjuntos`), `core/menu.py` y `core/urls.py` ("Proyectos" deja de ser provisional), `core/textos.py`, `static/css/bodega.css`; plantillas `proyectos/lista.html`, `proyecto.html`, `archivos.html`, `editar.html` y `parciales/` (`resultados`, `cabecera`, `etiquetas`); `test_files/test_iteracion_4_proyectos.py`, `test_iteracion_0_base.py`, `test_iteracion_1_ficha.py`, `revision_navegador.py`.
- **Lista** en `/proyectos/`: búsqueda (nombre, resumen, descripción), estado y etiqueta, con HTMX y sin JavaScript; los modificados más recientemente primero.
- **Ficha en pestañas como páginas propias** (PRY-7): Resumen (portada, descripción en Markdown, etiquetas, repositorio e historial de estados, sin plazos) y Archivos. Las demás pestañas se suman en los pasos 3 y 4. Subir, editar o quitar un archivo vuelve a la pestaña Archivos.
- **Formulario:** nombre, estado, resumen, etiquetas **separadas por comas** (se reutilizan las existentes sin distinguir mayúsculas; como máximo 10), repositorio, portada (solo al editar y si hay fotos; D-023) y descripción. Cambiar el estado lo anota en el historial.
- **Lo que encontró la revisión:**
  - axe marcó un salto de títulos: `### Idea` en la descripción daba `<h5>` bajo un `<h2>`. Ahora el filtro de Markdown corre los títulos para que el más alto del texto quede en `<h3>`, también en los componentes (un `## Conexión` suelto pasó de `<h4>` a `<h3>`: el test de la iteración 1 que esperaba `<h4>` esperaba el salto).
  - En modo oscuro, la insignia "Idea" y las etiquetas eran blancas: ahora usan los colores del tema.
  - La miniatura de la pestaña Archivos salía vacía en la captura: la revisión tomaba la foto antes de que cargara la imagen diferida. Ahora espera las imágenes y anota como problema la que no carga.
- **Sin secciones provisionales:** el test que las revisaba quedó vacío; ahora comprueba que **todas** las secciones del menú exigen sesión.
- **Tests:** 336 pasan (32 nuevos); `ruff` limpio; `check --deploy` sin avisos; revisión en navegador sin problemas (111 páginas en tres modos).

### Paso 3 — Objetivos y tareas

- **Archivos:** `proyectos/formularios.py` (`FormularioObjetivo`, `FormularioTarea`, `ConOrden`, `FilasDeTareas`, `FormularioSoloProyecto`, secciones `OBJETIVOS` y `TAREAS`), `proyectos/views.py` (`objetivos`, `editar_objetivos`), `proyectos/urls.py`, `proyectos/templatetags/proyectos.py` (`clase_avance`), `core/filas.py` (`filas()` acepta un `formset`); plantillas `proyectos/objetivos.html`, `editar_objetivos.html`, `parciales/tarea.html`; `test_files/test_iteracion_4_objetivos.py`, `test_iteracion_4_proyectos.py`, `revision_navegador.py`.
- **Pestaña "Objetivos y tareas":** cada objetivo con su estado, cómo resultó y sus tareas; al final, las tareas sin objetivo. Arriba, el avance: objetivos cumplidos y tareas hechas, sin contar lo descartado.
- **Formulario** con dos secciones de filas, sin JavaScript y todo o nada. El orden es opcional: una fila nueva sin número va al final. La tarea elige objetivo solo entre los del proyecto; para un objetivo recién escrito, "Guardar y seguir editando" primero. Si en el mismo envío se quita un objetivo y se le liga una tarea, las tareas se guardan antes y el borrado las deja sin objetivo, en vez de fallar.
- **Lo que encontró la revisión:**
  - Un error del paso 2: `_ficha()` usaba `consulta or Proyecto.objects`, y un QuerySet dentro de un `or` se evalúa entero: cada pestaña consultaba el proyecto dos veces. Ahora hay un límite de consultas en las tres pestañas.
  - Las filas nuevas traían el orden en 0 (el valor por defecto del modelo), así que lo nuevo quedaba primero, contra lo que dice la ayuda: ahora va vacío.
- **Tests:** 350 pasan (14 nuevos); `ruff` limpio; `check --deploy` sin avisos; revisión en navegador sin problemas (120 páginas en tres modos y objetivos guardados sin JavaScript).

### Paso 4 — Materiales, factibilidad y "en qué proyectos se usa"

- **Archivos:** `proyectos/servicios.py` (nuevo: `instalar`, `factibilidad`), `proyectos/formularios.py` (`FormularioMaterial`, `FilasDeMateriales`, `MATERIALES`, `FormularioInstalar`), `proyectos/views.py` (`materiales`, `editar_materiales`, `instalar_material`), `proyectos/urls.py`, `proyectos/templatetags/proyectos.py` (`clase_situacion`), `inventario/formularios.py` (`elegir_componente`, ahora común con `compras/formularios.py`), `inventario/views.py`; plantillas `proyectos/materiales.html`, `instalar.html`, `editar_filas.html` (antes `editar_objetivos.html`, ahora sirve a las dos páginas de filas), `parciales/proyectos_de_componente.html`, `inventario/componente.html`, `inventario/parciales/resultados.html`; `test_files/test_iteracion_4_materiales.py`, `revision_navegador.py`.
- **Pestaña "Materiales":** componente, rol, cantidad y situación. Arriba, **si se puede armar** con lo disponible y, si no, qué falta y cuánto, con el enlace de la última compra (FAC-3) y "anotar por comprar".
- **Formulario** (filas, todo o nada) de los materiales **no instalados**: considerado o asignado. **Asignar se limita a lo disponible para el proyecto** (lo disponible más lo que ya tenía reservado); si no alcanza, el error dice cuánto hay y propone dejarlo como considerado.
- **Instalar** (D-022): se elige de qué ubicación salen las piezas (solo nuevas o usadas con unidades suficientes; se propone la que tiene más). Descuenta, crea el `AjusteInventario` con el motivo "Instalado en «proyecto»" y deja el material instalado, todo en una transacción con bloqueo: un segundo envío no descuenta de nuevo. Un material considerado solo se instala si hay disponible, para no tomar piezas reservadas por otros proyectos. **Limitación:** las piezas salen de una sola ubicación; si están repartidas, hay que juntarlas antes. Desmontar y devolver (PRY-8) queda para después.
- **Ficha del componente:** "En proyectos" (FAC-5) y cuánto está reservado. La lista del inventario también muestra lo reservado.
- **Lo que encontró la revisión:**
  - La última compra de lo que falta usa `DISTINCT ON`: con `order_by('componente')` Django ordena por el nombre del componente (su `Meta.ordering`) y PostgreSQL lo rechaza. Va `componente_id`.
  - En el celular, la columna Acciones apretaba la tabla de materiales: "Instalar" pasó bajo la situación.
  - En el formulario, cinco columnas cortaban el nombre del componente: ahora van tres por fila.
  - La lista del inventario mostraba 3 disponibles con 4 en la caja sin decir por qué: ahora muestra "1 reservado".
- **Tests:** 370 pasan (20 nuevos); `ruff` limpio; `check --deploy` sin avisos; revisión en navegador sin problemas (135 páginas en tres modos e instalar un material sin JavaScript).

### Paso 5 — Cantidad mínima y lista de compras calculada

- **Archivos:** `proyectos/servicios.py` (`ultimas_compras`, extraída de `factibilidad`; `lista_de_compras`, `PorComprarCalculado`), `proyectos/exportar.py` (nuevo: CSV para Excel), `proyectos/views.py` (`lista_de_compras`, `lista_de_compras_csv`), `proyectos/urls_lista_de_compras.py` (nuevo), `core/urls.py`, `inventario/models.py` (`quedan_pocos`), `inventario/formularios.py`, `inventario/filtros.py` ("Bajo su mínimo"); plantillas `proyectos/lista_de_compras.html`, `compras/parciales/pestanas_por_comprar.html` (nuevas), `compras/por_comprar.html`, `inventario/editar.html`, `inventario/componente.html`, `inventario/parciales/resultados.html`; `test_files/test_iteracion_4_lista_de_compras.py`, `test_iteracion_3_por_comprar.py`, `revision_navegador.py`.
- **Cantidad mínima (INV-7):** en el formulario del componente. Con menos disponibles que el mínimo, la ficha y la lista muestran "Quedan pocos"; el filtro "Disponible" suma "Bajo su mínimo".
- **Lista de compras (FAC-6, D-026)** en "Por comprar", con dos pestañas: **Anotados** (la lista manual de la iteración 3) y **Lista de compras** (calculada). Por componente: cuánto comprar y **por qué** (cada proyecto con su cantidad, el mínimo, lo anotado y su nota), lo disponible y la última compra con enlace. Cuenta lo considerado en proyectos en idea, planificación o en curso; no lo asignado (ya reservado) ni lo instalado. Comprar = el mayor entre lo calculado (proyectos + mínimo − disponible) y lo anotado.
- **CSV para Excel (D-024):** `;`, UTF-8 con BOM, precio con coma decimal y `no-store`. Las celdas de texto que empiezan con `=`, `+`, `-`, `@`, tabulador o retorno van con `'` delante: un nombre como `=HYPERLINK(…)` no se ejecuta al abrir el archivo. Los números no se tocan.
- **Lo que encontró la revisión:** el test del menú de la iteración 3 contaba un solo `aria-current="page"`; ahora la pestaña "Anotados" también lo tiene, y el test lo comprueba de forma explícita.
- **Tests:** 393 pasan (21 nuevos); `ruff` limpio; `check --deploy` sin avisos; revisión en navegador sin problemas (141 páginas en tres modos).

### Paso 6 — Descargar la base en SQLite (D-027)

- **Archivos:** `core/exportar_sqlite.py` (nuevo), `core/views.py` (`descargar_base`), `core/urls.py`, `templates/core/inicio.html`; `test_files/test_iteracion_4_exportar_sqlite.py`, `revision_navegador.py`; OPERACION.md y ARQUITECTURA.md.
- **Botón** "Descargar la base (SQLite)" en la página de inicio, con lo que trae y lo que no. Por POST con CSRF (un enlace o una imagen ajena no lo disparan), solo con sesión, `no-store`; el nombre lleva la fecha y la hora (`bodega-2026-12-05-1430.sqlite3`). Cada descarga queda en el registro de accesos de Gunicorn (`POST /descargar-base/`, con la hora y la IP); el usuario no, porque Bodega no configura `LOGGING`.
- **Contenido:** 21 tablas con los mismos nombres y columnas que en Bodega (incluida la de etiquetas de proyectos) y `bodega_exportacion` con la fecha. **Sin** `auth_`, `django_`, `axes_` ni `auditlog_`: se exportan solo las apps de datos, y una revisión final rechaza el archivo si apareciera una de esas tablas. Fechas y montos originales; las claves foráneas, coherentes (`PRAGMA foreign_key_check` vacío).
- **Lo que encontró la revisión:**
  - Registrar una conexión extra en `django.db.connections` (el primer intento) cambia una configuración global que comparten las peticiones, y los tests lo rechazaron. Se usa una conexión propia, suelta.
  - `create_model()` ya crea las tablas de los ManyToMany: crearlas aparte fallaba.
- **Prueba en el contenedor** (solo lectura, `/tmp` en tmpfs, la base real): 245 KB, 21 tablas, ninguna prohibida, nada sobrante en `/tmp`. Sin sesión, `POST /descargar-base/` responde 403.
- **Tests:** 401 pasan (8 nuevos); `ruff` limpio; `check --deploy` sin avisos; revisión en navegador sin problemas, con la descarga verificada en el recorrido sin JavaScript (abre el archivo con `sqlite3`).

### Paso 7 — Cierre

- **Verificación de punta a punta** con la imagen tal como queda: 401 tests, `ruff` (estilo y formato) limpio, sin migraciones pendientes, `check --deploy` sin avisos, contenedores sanos. Desde la IP del WiFi, `/proyectos/`, `/por-comprar/lista/` y su CSV piden sesión; `/media/` no existe. Revisión en navegador sin problemas (141 páginas en tres modos y el recorrido sin JavaScript: pedidos, "por comprar", objetivos, instalar un material y descargar la base).
- **Documentos:** PRD (§12 y §13: PRY-1…5, PRY-7, FAC-1, FAC-3, FAC-6, INV-4 e INV-7 hechos; INV-5 y FAC-5 parciales), HISTORIAL, README y este documento.

## Resultado de la iteración

Bodega ya responde **"¿se puede armar este proyecto con lo que tengo? y si no, ¿qué falta?"** y **"¿qué tengo que comprar?"**, juntando los proyectos, los mínimos y lo anotado. Lo asignado a un proyecto deja de estar disponible para otro, y lo instalado sale del inventario con un ajuste que lo explica. Quedaron como piezas comunes `elegir_componente()`, `ultimas_compras()`, el CSV para Excel a salvo de fórmulas y la página de filas de un proyecto (`editar_filas.html`). Además, el Markdown ya no salta niveles de título y la revisión en navegador espera las imágenes antes de cada captura.

Quedó pendiente y conviene saberlo: **instalar saca de una sola ubicación**, **desmontar un proyecto y devolver lo instalado (PRY-8)** no existe todavía, y los **ajustes a mano** (INV-5: se perdió, se quemó) tampoco.

## Propuesta para la iteración siguiente

**Iteración 5 — Bitácora** (PRD §12): la pestaña que falta en los proyectos, para registrar avances, **errores y aciertos** que después serán artículos del blog. Requisitos BIT-1…3, BIT-7 y BIT-9, y se propone sumar BIT-5 (síntoma, causa y solución en los errores), porque es lo que más sirve para escribir "lo que salió mal".

- **Entrada rápida** desde el celular: tipo (avance, error, acierto, aprendizaje, decisión, nota), texto y foto en un solo formulario corto.
- Entradas con fecha, título y Markdown; ícono **y** texto por tipo, nunca solo color.
- Fotos y archivos en cada entrada (la bitácora como cuarto dueño de adjuntos, D-005).
- Marca **publicable** por entrada (por defecto, no), preparando la exportación al blog de la iteración 6.

Preguntas para el usuario antes de empezar:

1. **¿La bitácora es solo de proyectos,** o también quieres entradas sueltas (por ejemplo, "probé este sensor y no sirve") ligadas a un componente?
2. **Bloques de código con resaltado (BIT-6):** se propone dejarlo para la iteración del blog; en la bitácora el código se ve como bloque, sin colores. ¿Bien?
3. **Una vista con todas las bitácoras** (BIT-8, "todos mis errores"): ¿la quieres ya, o basta la pestaña de cada proyecto?

Ideas para más adelante, sin iteración asignada:

- **Ajustes a mano** del inventario con motivo (INV-5) y **desmontar** un proyecto (PRY-8): usan el mismo `AjusteInventario`.
- **Instalar desde varias ubicaciones**, como al recibir un pedido.
- **Respaldo automático** semanal (OPE-1), ahora con más datos que perder.
