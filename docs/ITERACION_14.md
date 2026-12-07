# Iteración 14 — Etiquetas navegables

| | |
|---|---|
| **Estado** | Cerrada (2026-12-06 – 2026-12-07) |
| **Decisiones** | D-072 a D-075 |

## Objetivo

Que las etiquetas sirvan para navegar, como las categorías: su propia página con todo lo que las lleva, editables en Config y desde cada elemento, con un selector buscable en los formularios. Antes, ajustes de uso pedidos por el usuario.

## Pedido

| N° | Pedido | Estado |
|---|---|---|
| P1 | Botones de guardar alineados a la derecha | Hecho (paso 1) |
| P2 | El paginador también arriba de las listas, a la derecha | Hecho (paso 1) |
| P3 | Un problema al subir una imagen y luego otra (componente 68) | Revisado (paso 1) |
| P4 | Etiquetas navegables, comunes, editables en cada elemento y en Config, con selector buscable (de la iteración 12). **Se comparten entre componentes y proyectos** (confirmado) | Hecho (pasos 3 y 4) |
| P5 | En la ficha de un componente, foto principal, descargar, editar y quitar como botones solo con ícono | Hecho (paso 2) |
| P6 | Un orden más coherente de la ficha del componente | Hecho (paso 2): «por pregunta», elegido por el usuario |
| P7 | Que el buscador busque en todos lados, con resultados diferenciados por tipo | Hecho (paso 2) |

## Plan por pasos

| Paso | Qué | Estado |
|---|---|---|
| 1 | Ajustes de uso: guardar y paginador a la derecha, paginador arriba; soltar algo que no es un archivo avisa | Hecho |
| 2 | Ficha del componente por pregunta, acciones de archivo con ícono, búsqueda en todo | Hecho |
| 3 | Etiquetas: su página, lista en Config, renombrar, fusionar y quitar; los chips llevan a su página | Hecho |
| 4 | Etiquetas: selector buscable con «crear al vuelo» y edición desde la ficha | Hecho |
| 5 | Cierre: el agente de IA usa las etiquetas por su nombre; documentación | Hecho |

## Resultado de cada paso

### Paso 1 — Ajustes de uso (D-072)

- **Botones de guardar** (`parciales/botones_guardar.html`): a la derecha, arriba y abajo; la explicación de «seguir editando», también.
- **Paginador** (`parciales/paginacion.html`): arriba y abajo de cada lista (inventario, ubicaciones, proyectos, pedidos, bitácora, la bitácora de un proyecto e historial de agentes), a la derecha; el de arriba se llama «Páginas de resultados, arriba» para el lector de pantalla. `core.listas.paginar` guarda el rango como lista: el generador se gastaba en el paginador de arriba y el de abajo salía sin números (lo mostró la captura).
- **Subir una imagen y luego otra (P3):** en el servidor no hubo error: la primera se guardó (adjunto 78, 22:53) y el segundo intento nunca se envió (no llegó ningún POST). Causa probable, corregida: soltar algo que no es un archivo del equipo (una imagen arrastrada desde otra página) no hacía nada, sin aviso, o el navegador abría la imagen. Ahora `soltar_archivo.js` lo recibe y avisa «Lo que soltó no es un archivo del equipo…: guárdelo primero y suéltelo, o elíjalo con el botón». La revisión en navegador prueba eso y **subir dos imágenes seguidas al mismo componente** (quedan las dos).
- La prueba de subir sin JavaScript se desplaza hasta la miniatura antes de revisarla (es de carga diferida y, con más fotos, quedaba fuera de la vista).
- **Tests:** 902 pasan; revisión en navegador sin problemas.

### Paso 2 — Ficha, acciones de archivo y búsqueda (D-073)

- **Ficha del componente** (`inventario/componente.html`), orden «por pregunta», elegido por el usuario: encabezado con la **foto principal** (la de la estrella o la primera, se abre en el visor) → cuánto hay y dónde (con ajustes) → especificaciones → explicación → fotos y documentos → enlaces → en proyectos y bitácora → equivalentes → compras → notas personales.
- **Acciones de cada archivo** (`archivos/parciales/acciones.html`, que ahora incluye la estrella): botones solo con ícono (estrella, `bi-download`, `bi-pencil`, `bi-trash`), con `aria-label` que nombra el archivo y `title` para quien usa el puntero. Valen en la ficha de componentes, proyectos, entradas y ubicaciones, en fotos y en la tabla de documentos.
- **Búsqueda global** (`core/busqueda.py`): suma **Ubicaciones** (a lo que hay en ella), **Categorías** y **Tiendas** (a su lista filtrada, con cuántos componentes o pedidos), **Etiquetas** (con cuántos componentes y proyectos; por ahora al inventario filtrado), **Objetivos y tareas** (a la pestaña Objetivos de su proyecto) y, en los componentes, sus enlaces y la nota de cada existencia. La página (`core/buscar.html`) tiene un índice de tipos con cuántos hay en cada uno, y la cantidad en cada título. El MCP `buscar` recibe lo mismo, sin cambios.
- **Consultas:** una por grupo; el árbol de categorías o ubicaciones, solo si alguna coincide (16 en total para «relé»).
- **Tests:** 904 pasan; revisión en navegador sin problemas (339 páginas).

### Paso 3 — Etiquetas navegables (D-074)

- **`core/etiquetas.py`** y **`core/urls_etiquetas.py`** (`/etiquetas/`): la lista con cuántos componentes y proyectos lleva cada una (`con_cuentas()`), la página de una (componentes, con los desactivados al final, y proyectos, más enlaces a sus listas filtradas), **renombrar** (reusa `core/catalogo_editar.html` y `botones_guardar`; sin comas y sin chocar con otra, sugiriendo fusionar), **fusionar** (las dos bloqueadas con `select_for_update`, en una transacción; no repite lo que ya tenía la otra) y **quitar** (dice de cuántos la saca; no borra nada más).
- `Etiqueta.get_absolute_url()`; los chips (`parciales/etiquetas.html`) son enlaces a su página, subrayados al pasar o enfocar; la búsqueda también lleva ahí.
- Config › Etiquetas, en el mapa del sitio («Una etiqueta» en lo de cada uno) y en la ayuda (07).
- La revisión en navegador suma 5 páginas; la prueba sin JavaScript de la bitácora con foto se desplaza hasta la imagen (carga diferida), como la de subir en el paso 1.
- **Tests:** 920 pasan; revisión en navegador sin problemas.

### Paso 4 — Selector de etiquetas y edición desde la ficha (D-075)

- **`static/js/etiquetas.js`:** cambia cada `input[data-etiquetas]` por las elegidas (chips con su botón «Quitar …», de 24 px como mínimo) y un combobox ARIA 1.2 que reusa los estilos de `buscador.js`. Sugiere las existentes sin tildes ni mayúsculas (hasta 30), termina en «Crear «…»» si lo escrito es nuevo; Enter o coma agrega (pegar «a, b» agrega las dos), Retroceso con el cuadro vacío quita la última, y lo escrito sin Enter se agrega al enviar. Avisa en `role=status` lo agregado, lo quitado, lo repetido y el máximo. El `input` original queda oculto con el texto con comas: el servidor no cambia y sin JavaScript se escribe como antes.
- Las sugerencias se piden a **`/etiquetas/nombres.json`** al enfocar el cuadro (`no-store`); así ni la ficha ni el formulario hacen otra consulta.
- **Desde la ficha** de un componente (bajo el nombre) o un proyecto (en Datos): `{% editar_etiquetas objeto %}` muestra los chips y un `<details>` «Editar etiquetas» (o «Agregar etiquetas») con solo ese campo, que se envía a **`/etiquetas/de/<componente|proyecto>/<id>/`** (`formulario_etiquetas_de`, el mismo `ConEtiquetas`) y vuelve a `#etiquetas` con el aviso; si no vale (más de 10, muy larga), lo dice en el aviso y no cambia nada.
- La ayuda del campo pasa a ser común: «Separadas por comas; al escribir aparecen las que ya existen.»
- **Revisión en navegador:** `revisar_etiquetas` (buscar «wi» → «wifi», crear una nueva, Retroceso, guardar sin Enter, y quitar desde la ficha), con axe con la lista abierta y en la ficha.
- **Tests:** 926 pasan; revisión en navegador sin problemas (360 páginas).

### Paso 5 — Cierre

- **Agentes de IA:** el filtro `etiqueta` de `componentes` y `proyectos` acepta su **nombre** (sin distinguir mayúsculas) además del id; uno que no existe responde 404 y sugiere la herramienta nueva **`etiquetas`** (`/api/v1/etiquetas/`: nombre, cuántos componentes y proyectos, url). El servidor MCP la ofrece (14 herramientas; 12 de lectura) y su `proyectos` suma el filtro. Hay que **reconectar el MCP** (`/mcp`) para verla.
- 928 tests; revisión en navegador sin problemas (360 páginas, claro, oscuro y celular); `ruff` limpio; sin migraciones; `check --deploy` sin avisos; desplegado.

## Resultado de la iteración

Las **etiquetas son navegables**: cada una tiene su página con los componentes y proyectos que la llevan (una sola lista para los dos), y a ella llevan los chips de fichas y listas y el buscador. En **Config › Etiquetas** se ven todas con sus cuentas, y se **renombran, fusionan y quitan**. Se ponen con un **selector buscable** que sugiere las existentes y crea al vuelo, en los formularios y **directamente desde la ficha**. El agente de IA las lista y filtra por su nombre.

Además, por pedidos del usuario: **botones de guardar y paginador a la derecha**, con el **paginador también arriba**; la **ficha del componente ordenada por pregunta** (cuánto hay; qué es; cómo se usa; de dónde viene), con su **foto principal junto al nombre**; las **acciones de cada archivo como botones con ícono**; y el **buscador llega a todo** (también ubicaciones, categorías, etiquetas, objetivos y tareas, tiendas, enlaces y notas de existencias) con los resultados **separados por tipo** y un índice arriba. Soltar algo que no es un archivo en la página de subida ahora avisa.

Quedaron como piezas comunes `core/etiquetas.py` (`con_cuentas`, `formulario_etiquetas_de`), el tag `{% editar_etiquetas objeto %}`, `static/js/etiquetas.js` y `archivos/parciales/acciones.html` (con la estrella adentro).

Conviene saber: quitar una etiqueta en uso está permitido (solo la saca; la confirmación dice de cuántos). Las sugerencias del selector se piden al enfocar el cuadro. Los cambios de etiquetas de un componente o proyecto (muchos a muchos) no quedan en la auditoría; renombrar, fusionar y quitar una etiqueta, sí.

## Propuesta para la iteración siguiente

De la revisión de coherencia de la iteración 13, sin elegir todavía:

- **R8 Respaldos automáticos** de la base y los archivos (recomendado: hoy no hay ninguno y un disco que falla se lleva todo).
- R3 ajustar cantidades desde la lista; R6 números en el inicio; R4 fechas uniformes; R2 ubicaciones en un solo lugar; R9 HTTPS en la casa.
- Más adelante (P13): editar la ayuda desde Bodega con un editor de Markdown simple.
