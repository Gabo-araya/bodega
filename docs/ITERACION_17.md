# Iteración 17 — El inicio con el uso real

| | |
|---|---|
| **Estado** | Cerrada (2026-12-26) |
| **Decisiones** | D-085 y D-086 |

## Objetivo

Que el inicio sirva con los datos que el taller tiene de verdad, no solo cuando todo está lleno.

## Pedido y evaluación

El usuario pidió revisar el inicio y proponer mejoras. Con los datos de ese día, las cinco tarjetas estaban vacías y ninguno de los cuatro proyectos (dos ideas y dos funcionando) aparecía.

| | Propuesta | Qué había | Dificultad |
|---|---|---|---|
| P1 | No remitir a la lista de compras cuando las ideas no tienen materiales | «Se pueden armar ahora» decía que lo que faltaba estaba ahí, y no había nada | Baja |
| P2 | «Por comprar» cuenta la lista de compras | Contaba solo lo anotado a mano | Baja |
| P3 | Las secciones vacías no ocupan una tarjeta | Cinco tarjetas, aunque dijeran «nada» | Baja |
| P4 | «Sus proyectos», con estado y portada | Solo los en curso | Media |
| P5 | Anotar en la bitácora desde cualquier página | Proyectos, el proyecto y su pestaña Bitácora | Baja |
| P6 | En el celular, menos alto antes de las secciones | Título, lema y cinco números ocupaban gran parte de la pantalla | Baja |
| P7 | Detalles: límite en «Se pueden armar» y la tarjeta una sola vez | Sin límite; la estructura copiada cinco veces | Baja |

## Decisiones del usuario

Ante las propuestas, «implementa las mejoras»: todas.

## Resultado

- **`core/inicio.py`:** `por_comprar` es el largo de `lista_de_compras()` (D-085). `resumen()` entrega `proyectos` (en curso primero, sin abandonados, con su portada y si le faltan materiales), `armables` con su límite y `faltan_materiales`.
- **`proyectos/servicios.py`:** `por_actividad()` (el orden de los proyectos en el inicio y al elegir dónde anotar); `armables()` acepta lo ya calculado.
- **Plantillas:** `core/parciales/tarjeta_inicio.html` y un cuerpo por sección; `proyectos/parciales/miniatura.html`, común con la lista de proyectos. El título queda solo para lectores de pantalla y se quitó el lema.
- **Anotar:** `/bitacora/nueva/` (`proyectos.views.elegir_bitacora`) elige el proyecto y lleva a su entrada rápida; está en «+ Nuevo», en la sección Bitácora y en el mapa del sitio.
- **CSS:** `.cifras` flexible; en el celular, tres números por fila.
- La ayuda (01 y 06) lo explica.
- **Tests:** `test_iteracion_17_inicio.py`; se actualizaron los del inicio de las iteraciones 7 y 16. El inicio hace hasta 16 consultas (antes 11), y no crecen con los datos.
- 992 tests pasan; revisión en navegador sin problemas (380 páginas); `ruff` limpio; sin migraciones.

Conviene saber: la pestaña «Por comprar» del inventario sigue contando **lo anotado**; el número del inicio cuenta la **lista de compras**, y lo dice debajo.

## Propuesta para la iteración siguiente

Usar el inicio unos días: ver si la bitácora empieza a llenarse con el acceso directo.
