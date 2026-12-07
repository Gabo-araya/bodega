# Iteración 16 — Coherencia: fechas, inicio, ajustes y ubicaciones

| | |
|---|---|
| **Estado** | Cerrada (2026-12-07) |
| **Decisiones** | D-080 a D-083 |

## Objetivo

Cerrar las propuestas de la revisión de coherencia de la iteración 13 que el usuario eligió: **R4** (fechas con un solo formato), **R6** (números en el inicio), **R3** (ajustar cantidades desde la lista) y **R2** (ubicaciones en un solo lugar).

## Decisiones del usuario

- **Elegidas:** R2, R3, R4 y R6.
- **R2:** «Config solo para ordenar» (entre «todo en Inventario», esta y «solo mover las rutas»).
- **R9 (HTTPS en la casa):** todavía no. Es parte de un cambio mayor en la red del usuario y se verá entonces.
- **Respaldos (R8):** fuera del proyecto (D-036).

## Plan por pasos

| Paso | Qué | Estado |
|---|---|---|
| 1 | R4: fechas con un solo formato, larga en fichas y corta en listas | Hecho |
| 2 | R6: una fila de números en el inicio, cada uno con su enlace | Hecho |
| 3 | R3: «Ajustar» en la columna «Acciones» del inventario | Hecho |
| 4 | R2: ubicaciones en un solo lugar; revisión en navegador, documentación y cierre | Hecho |

## Resultado de cada paso

### Paso 1 — Fechas con un solo formato (D-080)

- **`core/fechas.py`:** `texto(valor, corta, hora)` y `etiqueta_time(...)`, que entrega `<time datetime="…">` con la fecha para máquinas (ISO, con zona horaria si la tiene) y el texto en hora de Chile. Larga: «6 de diciembre de 2026»; corta: «6 dic 2026»; con hora se agrega «, 14:30».
- **`core/templatetags/fechas.py`:** los filtros `{{ x|fecha }}` y `{{ x|fecha_hora }}`, con `'corta'` para las listas. Un estilo desconocido es un error de plantilla.
- **Larga** en fichas y textos: componente (registrado, modificado, ajustes), pedido, proyecto (cambios de estado, materiales, publicación), entrada de bitácora, artículo y galería. **Corta** en listas: proyectos, bitácora, tokens de los agentes, historial de los agentes (ya sin segundos) y las últimas entradas del inicio. El nombre de un pedido («Tienda del 5 de enero de 2026») usa la misma función.
- Se quitó la parcial `proyectos/parciales/fecha_entrada.html`: era solo la fecha.
- Las fechas que antes no tenían `<time>` (registrado, modificado, pedido, materiales) ahora lo tienen.
- **Tests:** `test_iteracion_16_fechas.py`, que también revisa que ninguna plantilla use `|date`.
- 949 tests pasan; revisión en navegador sin problemas (375 páginas); `ruff` limpio; sin migraciones; `check --deploy` sin avisos; desplegado.

### Paso 2 — El taller en números (D-081)

- **`core/inicio.py`:** `resumen()` entrega `cifras`: componentes activos, unidades (la suma de sus existencias), por comprar, pedidos por recibir, proyectos en curso y bajo su mínimo. Las listas cortas del inicio y los números usan las mismas consultas, así que nunca se contradicen.
- **`_cifras()`:** junta todas las cuentas en una sola consulta (`SELECT (SELECT COUNT(*) FROM (…)), …`). Cada parte la arma el ORM con sus parámetros; `_cifras` solo la envuelve. El inicio hace una consulta más que antes (11 como máximo).
- **`templates/core/inicio.html`:** una sección «El taller en números» (título oculto) con una lista de enlaces; cada uno lleva a su lista con el mismo filtro (`?stock=pocos`, `?estado=pendientes`, `?estado=en_curso`). Los números grandes usan el separador de miles chileno. CSS `.cifras` (grilla que se acomoda al ancho: cinco en una fila en el escritorio, dos por fila en el celular) y `.cifra`.
- La ayuda (01) lo explica.
- **Tests:** `test_iteracion_16_inicio.py` (cifras con datos y sin datos, enlaces y separador de miles); `test_iteracion_7_inicio.py` acepta una consulta más.
- 952 tests pasan; revisión en navegador sin problemas (375 páginas); `ruff` limpio; sin migraciones; `check --deploy` sin avisos; desplegado.

### Paso 3 — Ajustar desde la lista (D-082)

- **`templates/inventario/parciales/resultados.html`:** en la columna «Acciones», «Ajustar» junto a «Editar». Con una sola existencia lleva a `inventario:ajustar` con `?volver=` (la lista con sus filtros y su página); con varias, a la ficha en `#titulo-existencias`; sin existencias no aparece. Usa las existencias que la lista ya trae: ninguna consulta más.
- **`parciales/boton_accion.html`:** el botón de las columnas «Acciones» (ícono, verbo y sobre qué actúa; solo el ícono entre el celular y la pantalla mediana). `boton_editar.html` ahora la usa.
- **`inventario.views.ajustar`:** con `?volver=` (`core.catalogos.destino_local`, que solo acepta rutas de este sitio), ajustar y cancelar vuelven ahí; sin él, a la ficha como antes.
- La ayuda (02) lo explica.
- **Revisión en navegador:** `revisar_ajustar_desde_lista` (ajusta desde la lista filtrada y revisa que vuelva con el mensaje; en el celular, que la columna siga oculta) y la página nueva `inventario-tras-ajustar`.
- **Tests:** `test_iteracion_16_ajustar.py` (directo con una existencia, a la ficha con varias, sin botón sin existencias, vuelve a la lista, ignora un `volver` a otro sitio y sin `volver` sigue igual).
- 959 tests pasan; revisión en navegador sin problemas (377 páginas); `ruff` limpio; sin migraciones; `check --deploy` sin avisos; desplegado.

### Paso 4 — Ubicaciones en un solo lugar y cierre (D-083)

- **Rutas:** crear, editar, quitar y subir fotos de una ubicación pasan a `inventario/urls.py` (`/inventario/ubicaciones/nueva/`, `<pk>/`, `<pk>/quitar/`, `<pk>/adjuntos/nuevo/`, con los nombres `inventario:ubicacion…`). En `core/urls_config.py` quedan el árbol y ordenarlo (`_ordenar`); las direcciones viejas redirigen con 301 y su consulta (`_antes`). `Ubicacion.get_absolute_url` lleva a su página en el inventario; el menú marca Inventario.
- **`inventario/config.py`:** `RUTA` (dónde están las rutas de cada árbol) reemplaza a `SINGULAR`; `SOLO_ORDENAR`. Guardar y quitar vuelven a la pestaña (`UBICACIONES.ruta_lista`); ordenar sin JavaScript vuelve al árbol. `Textos.seccion` pone «Inventario» en el título de la pestaña del navegador de sus páginas.
- **Config › Ordenar ubicaciones:** sin «Nueva ubicación» ni las acciones de cada una; dice que lo demás está en Inventario › Ubicaciones, con el enlace. Sin JavaScript, cada una tiene «Editar» (para cambiar su número de orden), que vuelve al árbol. Config, el mapa del sitio y la ayuda (03) lo nombran así.
- **Su página** (`inventario/parciales/ubicacion_otras_acciones.html`): «Otras acciones» con «Agregar una dentro de esta» y «Quitar». Las filas de la pestaña tienen `id="nodo-…"`, adonde vuelve guardar.
- **Tests:** `test_iteracion_16_ubicaciones.py` (redirecciones, árbol solo para ordenar, categorías enteras en Config, su página, quitar, ordenar sin JavaScript, crear al vuelo, menú y títulos); se actualizaron las direcciones en los tests de las iteraciones 11 a 13.
- 974 tests pasan; revisión en navegador sin problemas (377 páginas, claro, oscuro y celular); `ruff` limpio; sin migraciones; `check --deploy` sin avisos; desplegado.

## Resultado de la iteración

**Bodega es más coherente:** las fechas se leen igual en todas partes (larga en fichas, corta en listas, siempre en `<time>`); **el inicio muestra el taller en números** (componentes y unidades, por comprar, pedidos por recibir, proyectos en curso y bajo su mínimo), cada uno con el enlace a su lista; **las cantidades se ajustan desde la lista del inventario**, que vuelve a la lista con sus filtros; y **las ubicaciones se manejan en un solo lugar**, Inventario › Ubicaciones, mientras Config solo ordena su árbol.

Quedaron como piezas comunes los filtros `fecha` y `fecha_hora` (`core/fechas.py`), `core.inicio._cifras` (varias cuentas en una consulta) y `parciales/boton_accion.html` (los botones de las columnas «Acciones»).

Conviene saber: en el celular la columna «Acciones» sigue oculta (R7): se ajusta y edita desde la ficha. Las direcciones viejas de las ubicaciones en Config siguen funcionando por redirección. HTTPS (R9) queda para el cambio de la red; los respaldos quedan fuera del proyecto (D-036).

## Propuesta para la iteración siguiente

La revisión de coherencia de la iteración 13 quedó resuelta (R9 espera el cambio de la red). El usuario decide lo próximo; si sirve, una nueva revisión de coherencia y usabilidad con el uso real de estas semanas.
