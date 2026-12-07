# Iteración 14 — Etiquetas navegables

| | |
|---|---|
| **Estado** | En curso desde el 2026-12-06 |
| **Decisiones** | D-072, D-073, D-074 |

## Objetivo

Que las etiquetas sirvan para navegar, como las categorías: su propia página con todo lo que las lleva, editables en Config y desde cada elemento, con un selector buscable en los formularios. Antes, ajustes de uso pedidos por el usuario.

## Pedido

| N° | Pedido | Estado |
|---|---|---|
| P1 | Botones de guardar alineados a la derecha | Hecho (paso 1) |
| P2 | El paginador también arriba de las listas, a la derecha | Hecho (paso 1) |
| P3 | Un problema al subir una imagen y luego otra (componente 68) | Revisado (paso 1) |
| P4 | Etiquetas navegables, comunes, editables en cada elemento y en Config, con selector buscable (de la iteración 12). **Se comparten entre componentes y proyectos** (confirmado) | Paso 3 hecho (página, renombrar, fusionar, quitar); paso 4: selector buscable y edición desde la ficha |
| P5 | En la ficha de un componente, foto principal, descargar, editar y quitar como botones solo con ícono | Hecho (paso 2) |
| P6 | Un orden más coherente de la ficha del componente | Hecho (paso 2): «por pregunta», elegido por el usuario |
| P7 | Que el buscador busque en todos lados, con resultados diferenciados por tipo | Hecho (paso 2) |

## Plan por pasos

| Paso | Qué | Estado |
|---|---|---|
| 1 | Ajustes de uso: guardar y paginador a la derecha, paginador arriba; soltar algo que no es un archivo avisa | Hecho |
| 2 | Ficha del componente por pregunta, acciones de archivo con ícono, búsqueda en todo | Hecho |
| 3 | Etiquetas: su página, lista en Config, renombrar, fusionar y quitar; los chips llevan a su página | Hecho |
| 4 | Etiquetas: selector buscable con «crear al vuelo» y edición desde la ficha | Pendiente |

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
