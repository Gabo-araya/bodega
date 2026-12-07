# Iteración 16 — Coherencia: fechas, inicio, ajustes y ubicaciones

| | |
|---|---|
| **Estado** | En curso |
| **Decisiones** | D-080 a … |

## Objetivo

Cerrar las propuestas de la revisión de coherencia de la iteración 13 que el usuario eligió: **R4** (fechas con un solo formato), **R6** (números en el inicio), **R3** (ajustar cantidades desde la lista) y **R2** (ubicaciones en un solo lugar).

## Decisiones del usuario

- **Elegidas:** R2, R3, R4 y R6.
- **R9 (HTTPS en la casa):** todavía no. Es parte de un cambio mayor en la red del usuario y se verá entonces.
- **Respaldos (R8):** fuera del proyecto (D-036).

## Plan por pasos

| Paso | Qué | Estado |
|---|---|---|
| 1 | R4: fechas con un solo formato, larga en fichas y corta en listas | Hecho |
| 2 | R6: una fila de números en el inicio, cada uno con su enlace | Hecho |
| 3 | R3: «Ajustar» en la columna «Acciones» del inventario | Hecho |
| 4 | R2: ubicaciones en un solo lugar; revisión en navegador, documentación y cierre | Pendiente |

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
