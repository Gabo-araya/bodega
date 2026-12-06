# Iteración 12 — Fotos de las ubicaciones y Markdown a la vista

| | |
|---|---|
| **Estado** | Cerrada el 2026-12-06 |
| **Decisiones** | D-060, D-061, D-062, D-063, D-064, D-065, D-066, D-067, D-068 |

## Objetivo

Encontrar las cosas en el taller viendo la foto de cada caja o cajón, y leer los archivos Markdown sin descargarlos.

## Pedido y evaluación

| N° | Pedido | Qué había | Dificultad |
|---|---|---|---|
| P1 | Poner imágenes en las ubicaciones (pedido con «necesito», en `/config/ubicaciones/<id>/`) | Una ubicación solo tenía nombre, lugar, descripción y orden | Baja: la ubicación pasa a ser un dueño más de adjuntos (D-005) |
| P3 | Imágenes de los proyectos en `/proyectos/` y en `/proyectos/<id>/` (pedido durante la iteración) | La portada solo si se elegía, y solo en el resumen | Baja: como la foto representativa (D-057) |
| P4 | En el inventario, una pestaña con la lista de ubicaciones y su foto (pedido durante el paso 2) | Las ubicaciones solo en Config | Baja |
| P5 | El texto alternativo se completa solo con el título, en todos los lugares donde se agregan archivos (pedido durante el paso 3) | Se escribe a mano; es obligatorio en imágenes | Baja |
| P6 | Usar la foto de la ubicación en «Fotos y documentos» de la ficha del componente (pedido durante el paso 4) | Solo se ve, junto a la cantidad | Media |
| P8 | Usar fotos de otros componentes, además de documentos (pedido durante el paso 5) | Solo documentos (DOC-8) | Media |
| P9 | Las imágenes se abren en una ventana modal, con la opción de abrirlas más grandes en una ventana nueva (pedido al cerrar el paso 5) | Se abren en la misma pestaña | Media |
| P10 | Una estrella en una de las imágenes (no en los documentos) para designarla foto principal, en componentes, ubicaciones, proyectos y donde haya imágenes; se ve en las listas y como imagen representativa (pedido durante el paso 6) | Se elige en un desplegable al editar (componente, proyecto); las ubicaciones usan la primera | Media |
| P11 | Análisis de la estructura, mapa del sitio y una ayuda básica de cómo funciona; el buscador también busca en la ayuda (pedido al cerrar el paso 6) | No hay ayuda ni mapa | Media |
| P13 | Un editor WYSIWYG simple de Markdown para los temas de la ayuda (pregunta al cerrar) | La ayuda son archivos en el código | Media: se propone para más adelante |
| P12 | Etiquetas navegables, editables en los elementos y en Config, comunes a todo, con un selector buscable (pedido durante el paso 7) | Texto separado por comas; compartidas entre componentes y proyectos (D-038) | Alta: se propone como iteración 13 |
| P7 | Al guardar o cancelar una ubicación, volver a donde vino (pedido durante el paso 4) | Vuelve a Config | Baja |
| P2 | Ver los `.md` formateados (idea 1 de la propuesta de la iteración 11, elegida por el usuario) | Solo se descargaban (D-059) | Baja: el mismo Markdown saneado de la explicación |

## Decisiones del usuario

1. **Cuántas fotos:** varias, como adjuntos, con documentos también si hace falta → D-060.
2. **Dónde verlas:** en su página de Config y en la ficha del componente, junto a cada existencia; no en el árbol → D-060.
3. **Cómo ver un `.md`:** un enlace a una página que lo muestra formateado, como hoy se abre un PDF → D-061.
4. **En qué dueños:** en todos → D-061.
8. **Foto de la ubicación en la ficha:** «Ambas cosas (Recomendado)»: aparecen en «Fotos y documentos», marcadas «de la ubicación X», y se pueden elegir como foto representativa.
10. **Orden de lo que sigue:** «Cerrar la 12 y MCP en la 13»; el MCP, «Lectura primero, escritura después», con historial de cada acción del agente y sin eliminar. Las etiquetas pasan a la 14.
9. **Volver tras editar una ubicación:** «A donde vino (Recomendado)»: a la pestaña del inventario (con sus filtros) o a Config.
6. **Pestaña Ubicaciones:** «similar a la de inventario» (el usuario corrigió una primera versión en tarjetas) → D-063.
5. **Portadas de los proyectos:** como en el inventario (D-057), sin preguntar más: la elegida o la primera de sus fotos, también en la lista → D-062.

## Diseño

- **Ubicaciones (D-060):** `Adjunto.ubicacion`, con su nombre en `DUENOS` (la restricción «un solo dueño» la incluye). `Ubicacion.get_absolute_url()` es su página de Config y `migas()` llega a ella. La página de editar muestra «Fotos y documentos» bajo el formulario (la parcial común) y la ruta `/config/ubicaciones/<id>/adjuntos/nuevo/` usa `archivos.views.subir`. En la ficha, la consulta de existencias trae la primera foto de cada ubicación con `archivos.models.primera_foto()`, la misma subconsulta que la foto representativa (D-057).
- **Markdown (D-061):** el título de un `.md` en la tabla de documentos lleva a una página con el contenido pasado por `core/textos.py`; la descarga sigue igual.

## Plan por pasos

| Paso | Contenido | Estado |
|---|---|---|
| 1 | Fotos y documentos en las ubicaciones (D-060) | Hecho |
| 2 | Portadas de los proyectos en la lista y en el resumen (D-062) | Hecho |
| 3 | Pestaña «Ubicaciones» en el inventario, con su foto (D-063) | Hecho |
| 4 | El texto alternativo, desde el título (D-064) | Hecho |
| 5 | Fotos de la ubicación y de otros componentes en la ficha, y volver a donde vino al editar una ubicación (D-065) | Hecho |
| 6 | Ver los `.md` formateados (D-061) | Hecho |
| 7 | Las imágenes en una ventana modal (P9, D-066) | Hecho |
| 8 | La estrella: foto principal (P10, D-067) | Hecho |
| 9 | Análisis de la estructura, mapa del sitio y ayuda, también en el buscador (P11, D-068) | Hecho |
| 10 | Revisión en navegador, documentación y cierre | Hecho |

## Resultado de cada paso

### Paso 1 — Fotos y documentos en las ubicaciones

- **Archivos:** `archivos/models.py` (`Adjunto.ubicacion`, `DUENOS`, `primera_foto()`); migración `archivos/0006_adjuntos_de_ubicaciones`; `archivos/views.py` (`CON_DUENO`) y `archivos/admin.py` (lo usa también); `inventario/models.py` (`Ubicacion.get_absolute_url`, `migas`; `con_foto()` usa `primera_foto()`); `inventario/config.py` (`agregar_adjunto`, y los adjuntos en la página de editar); `core/catalogos.py` (`editar` acepta contexto extra); `core/urls_config.py`; `inventario/views.py` (existencias con la foto de su ubicación); plantillas `core/catalogo_editar.html` e `inventario/componente.html`; `test_files/test_iteracion_12_ubicaciones.py`.
- **En Config:** la página de una ubicación (no la de una nueva, ni la de una categoría) tiene «Fotos y documentos» con «Agregar archivo»: fotos sin EXIF y con miniatura, documentos, arrastrar y soltar, editar y quitar, como en un componente. Al subir, vuelve a esa página.
- **En la ficha del componente:** junto a cada existencia, la primera foto de su ubicación (56 px), que lleva a verla grande; el nombre de la ubicación ahora lleva a su página. Sin consultas de más: la foto viene en la misma consulta de las existencias (test con el máximo de siempre, 14).
- **También:** la búsqueda global encuentra esos archivos («Foto de Estante A › Caja») y lleva a la ubicación. Una ubicación con archivos no se quita («1 adjunto»), como lo demás que la usa.
- **Revisión en navegador:** 294 páginas, 0 problemas (nuevas: la ubicación con su foto y subir a una ubicación). Capturas revisadas (la caja con su foto en Config; la ficha en oscuro con la foto junto a la existencia).
- **Tests:** 740 pasan (9 nuevos); `ruff` limpio; migración aplicada en la base real; `check --deploy` sin avisos.

### Paso 2 — Portadas de los proyectos

- **Archivos:** `archivos/models.py` (`fotos()`: las fotos en el orden de su página, la base de `primera_foto()` y de la portada por defecto); `proyectos/views.py` (la lista con `portada_lista_id`; el resumen con `portada`); `proyectos/formularios.py` (la portada sin elegir dice «La primera de sus fotos»); plantillas `proyectos/parciales/resultados.html`, `proyectos/proyecto.html` y `proyectos/archivos.html`; `test_files/test_iteracion_12_portada.py`.
- **En la lista:** la miniatura de su portada, o de su primera foto, a la izquierda del nombre, como en el inventario; sin fotos, un cuadrado con el ícono de proyectos (oculto en el celular). Una sola subconsulta para todas las filas (test).
- **En el resumen:** sin portada elegida, se muestra la primera de sus fotos, con «la primera de sus fotos; elija la portada». Solo cuentan las fotos de su pestaña «Archivos», las mismas que se pueden elegir; las de la bitácora no. El artículo del blog sigue usando solo la portada elegida (test).
- **Tests cambiados:** dos tests de consultas del resumen suben su máximo en una (la primera foto, cuando no hay portada elegida), con el motivo anotado.
- **Revisión en navegador:** 294 páginas, 0 problemas, en dos pasadas. Se corrigió una prueba frágil de la revisión: devolver el orden del primer nivel arrastrando dependía de la altura de la pantalla del celular (cada elemento de ese nivel lleva sus hijas y es muy alto); ahora se devuelve con «Subir» y arrastrar se prueba dentro de un nodo. Capturas revisadas (lista en oscuro y en el celular).
- **Tests:** 746 pasan (6 nuevos); `ruff` limpio; sin migraciones; `check --deploy` sin avisos.

### Paso 3 — Pestaña Ubicaciones en el inventario

- **Archivos:** `inventario/filtros.py` (`FiltrosUbicaciones`, `filtrar_ubicaciones`); `inventario/views.py` (`ubicaciones`) e `inventario/urls.py` (`/inventario/ubicaciones/`); plantillas `inventario/ubicaciones.html`, `inventario/parciales/resultados_ubicaciones.html` e `inventario/parciales/pestanas.html`; `parciales/total.html` (acepta un `plural`: «3 ubicaciones», no «ubicacións»); `test_files/test_iteracion_12_pestana_ubicaciones.py`.
- **Cómo es:** como la lista de componentes. Búsqueda sin tildes en el nombre y la descripción, «Dentro de» (esa ubicación y lo de adentro), el total anunciado, paginación y HTMX. Cada fila, en el orden del árbol: la primera foto (lleva a verla grande) o un cuadrado con el ícono, la ruta, la descripción, «Agregar foto» si no tiene, «Editar» (su página en Config), cuántos componentes tiene y «Ver qué hay» (el inventario filtrado por ella). La ruta llega armada desde el árbol: sin subir por los padres de cada una (test de consultas).
- **Corrección del usuario:** una primera versión en tarjetas no se entregó; el usuario pidió que fuera «similar a la de inventario».
- **Revisión en navegador:** 300 páginas, 0 problemas (nuevas: la pestaña, con y sin filtro). Capturas revisadas (claro y celular).
- **Tests:** 758 pasan (12 nuevos); `ruff` limpio; sin migraciones; `check --deploy` sin avisos.

### Paso 4 — El texto alternativo, desde el título

- **Archivos:** `archivos/formularios.py` (`FormularioSubida`: `data-alternativo-de`, ayuda nueva y `clean_texto_alternativo`); `static/js/alternativo.js` (nuevo, cargado en `base_comun.html`); `static/js/soltar_archivo.js` (avisa el título que pone); `proyectos/formularios.py` (entrada rápida); `test_files/test_iteracion_12_alternativo.py`.
- **Cómo es:** en todos los formularios de subida (comparten `FormularioSubida`), el texto alternativo repite el título mientras se escribe o al soltar un archivo, hasta que se escriba otro; si se borra, vuelve a copiar. Sin JavaScript, una imagen sin texto alternativo toma el título. Los documentos no lo reciben. Al editar un adjunto se sigue exigiendo (ACC-3).
- **Tests cambiados:** `test_imagen_sin_texto_alternativo_rechazada` pasa a `..._usa_el_titulo` (y el aviso «vuelva a elegirlo» se prueba sin título); la entrada rápida ya no tiene el error de texto alternativo.
- **Revisión en navegador:** 0 problemas. Nuevo: escribir el título lo copia, uno escrito a mano se respeta, y soltar un archivo también lo llena.
- **Tests:** 766 pasan (8 nuevos); `ruff` limpio; sin migraciones; `check --deploy` sin avisos.

### Paso 5 — Fotos ajenas en la ficha; volver a donde vino

- **Archivos:** `inventario/documentos.py` (`de` devuelve también las fotos de sus ubicaciones, en la misma consulta; `disponibles` ofrece fotos); `inventario/models.py` (`Componente.fotos_elegibles`, y `clean` la usa); `inventario/formularios.py` (la foto representativa dice de dónde viene cada opción; el archivo de otro componente, buscable); `inventario/views.py` (ficha y `soltar_documento`); `core/catalogos.py` (`destino_local` y `?volver=`); plantillas `archivos/parciales/adjuntos.html`, `archivos/parciales/galeria.html`, `inventario/documentos.html` («Archivos de otros componentes») y las de la pestaña Ubicaciones; `test_files/test_iteracion_12_fotos_ajenas.py`.
- **Cómo es:** en «Fotos y documentos» de la ficha aparecen «Fotos de otros componentes» y «Fotos de sus ubicaciones», cada una con su origen enlazado. Al editar el componente, la foto que se ve en la lista se elige entre las suyas, las de otros componentes que usa y las de sus ubicaciones. Desde la pestaña Ubicaciones, «Editar» y «Agregar ubicación» llevan `?volver=` con los filtros: guardar y cancelar vuelven ahí.
- **Seguridad:** `volver` solo acepta rutas de este sitio (empieza con una sola `/`, mismo host); otra dirección se ignora. Hay tests con `https://`, `//`, `/\\` y `javascript:`.
- **Pedido durante el paso:** «que se puedan usar fotos de otros componentes también, además de docs» (P8).
- **Tests cambiados:** dos de la iteración 10 que esperaban que no se ofrecieran ni aceptaran fotos de otros.
- **Revisión en navegador:** 0 problemas. Nuevo: pestaña → Editar → Cancelar vuelve con el filtro. Capturas de la ficha revisadas.
- **Tests:** 778 pasan (13 nuevos); los conteos de consultas de la ficha no cambian; `ruff` limpio; sin migraciones; `check --deploy` sin avisos.

### Paso 6 — Leer los `.md` formateados

- **Archivos:** `archivos/views.py` (`leer`, `LARGO_LECTURA` de 1 MB), `archivos/urls.py` (`/archivos/<pk>/leer/`), `archivos/models.py` (`es_markdown`, `url_lectura`); plantillas `archivos/leer.html` y `archivos/parciales/titulo_archivo.html` (el título de un documento, enlazado si se puede leer; reemplaza dos copias en `adjuntos.html`); ayuda del campo de subida; `test_files/test_iteracion_12_leer_markdown.py`.
- **Cómo es:** en cualquier dueño, el título de un `.md` (también el compartido por otro componente) lleva a una página con el contenido formateado por `core.textos` (nh3, código coloreado, diagramas Mermaid), sus migas, «Descargar» y «Volver». Sus títulos empiezan bajo el `<h1>` del adjunto. Más de 1 MB no se formatea: se ofrece descargarlo.
- **Seguridad:** el HTML del archivo se sanea con nh3, como el de la explicación (test con `<script>`, `onerror` y `javascript:`); `/archivos/<pk>/` sigue entregándolo como descarga de texto.
- **Tests cambiados:** el de la iteración 11 que esperaba el título sin enlace.
- **Revisión en navegador:** 303 páginas, 0 problemas (nueva: `leer-markdown`). Captura revisada: título, código coloreado y diagrama dibujado.
- **Tests:** 788 pasan (9 nuevos); `ruff` limpio; sin migraciones; `check --deploy` sin avisos.

### Paso 7 — Las imágenes en un visor

- **Archivos:** `templates/parciales/visor_imagen.html` (incluido en `base.html`), `static/js/visor.js` (cargado en `base_comun.html`), `static/css/bodega.css` (`.visor`, `.visor-foto`); `data-visor` en `archivos/parciales/adjuntos.html`, `archivos/parciales/galeria.html`, `proyectos/parciales/entrada.html`, `proyectos/proyecto.html` (portada), `inventario/componente.html` (foto de la ubicación) e `inventario/parciales/resultados_ubicaciones.html`; `test_files/test_iteracion_12_visor.py`.
- **Cómo es:** ver D-066. El título va en `data-visor` (escapado por Django; test con `<script>`).
- **Tests cambiados:** dos de la iteración 12 que esperaban el enlace sin `data-visor`.
- **Revisión en navegador:** 0 problemas. Nuevo: abrir con el teclado, que cargue la imagen con su texto alternativo y el enlace a la ventana nueva, cerrar con Esc y que el foco vuelva a la miniatura; captura `visor-abierto` revisada. La CSP sin `'unsafe-eval'` no deja a Playwright evaluar texto con `wait_for_function`: se espera con selectores.
- **Tests:** 792 pasan (3 nuevos); `ruff` limpio; sin migraciones; `check --deploy` sin avisos.

### Paso 8 — La estrella: foto principal

- **Archivos:** `archivos/views.py` (`principal`, `CAMPO_PRINCIPAL`) y `archivos/urls.py`; `archivos/models.py` (`foto_de_lista`, usada por `Componente.objects.con_foto`, la lista de proyectos, `filtrar_ubicaciones` y la ficha); `inventario/models.py` (`Ubicacion.foto` y su `clean`; migración `inventario/0013_foto_principal_de_ubicacion`); contextos `estrella` en la ficha del componente, la pestaña Archivos del proyecto y la página de la ubicación; plantillas `archivos/parciales/estrella.html` (nueva), `adjuntos.html`, `galeria.html` (las fotos de la bitácora, sin estrella), `proyectos/archivos.html`; CSS `.estrella`; `test_files/test_iteracion_12_estrella.py`.
- **Cómo es:** ver D-067. La anotación de la pestaña Ubicaciones pasa de `foto_id` a `foto_lista_id` (el nombre `foto_id` ya es el del campo).
- **Seguridad:** solo POST con CSRF y sesión; solo imágenes con miniatura; con `componente`, solo una de `fotos_elegibles` (si no, 404).
- **Revisión en navegador:** 309 páginas, 0 problemas. Nuevo: marcar la estrella en la ficha (queda `aria-pressed="true"`) y desmarcarla; captura revisada.
- **Tests:** 803 pasan (11 nuevos); `ruff` limpio; migración aplicada en la base real; `check --deploy` sin avisos.

### Paso 9 — Análisis de la estructura, mapa del sitio y ayuda

**Análisis de la estructura** (antes de este paso):

| Sección del menú | Páginas (prefijos) | Observación |
|---|---|---|
| Inventario | `/inventario/` (componentes, ficha, editar, CSV, pestaña Ubicaciones), `/por-comprar/` (y la lista de compras de los proyectos en `/por-comprar/lista/`), `/pedidos/` | Cuatro pestañas bajo una sección; las direcciones de Por comprar y Pedidos no empiezan con `/inventario/` (D-052: el menú las marca por prefijo) |
| Proyectos | `/proyectos/` y cada proyecto con 7 pestañas; su bitácora en `/proyectos/<id>/bitacora/` | La sección Bitácora (`/bitacora/`) reúne las entradas, pero cada una vive bajo su proyecto |
| Bitácora | `/bitacora/` | Una sola página |
| Config | `/config/` (tema, base, admin), categorías, ubicaciones y tiendas | Las ubicaciones se consultan en el inventario y se editan en Config: dos lugares |
| (sin menú) | `/buscar/`, `/archivos/<id>/…` (ver, leer, descargar, principal, editar, quitar), `/entrar/`, `/salir/`, `/descargar-base/`, `/admin/` | Faltaban una ayuda y una vista de conjunto |

Hallazgos y lo que se hizo:

1. **No había ayuda ni mapa.** Ahora `/ayuda/` (8 temas) y `/mapa/`, con un pie en todas las páginas.
2. **Las ubicaciones, entre dos secciones.** Las migas de su página ya llevan al inventario (pedido del usuario). Queda que el menú marque Config al editarlas; una opción para más adelante es mover su edición a `/inventario/ubicaciones/<id>/`.
3. **El buscador no cubría la ayuda.** Ahora sí (grupo «Ayuda»).
4. **Para las próximas iteraciones:** la API `/api/` del MCP (13) y las páginas de etiquetas (14) se agregan al mapa y a la ayuda cuando existan.

- **Archivos:** `core/ayuda.py`, `core/textos_ayuda/*.md` (8 temas), `core/mapa.py`, `core/views.py` (`ayuda`, `ayuda_tema`, `mapa`), `core/urls.py`, `core/busqueda.py` (grupo Ayuda), plantillas `core/ayuda.html`, `core/ayuda_tema.html`, `core/mapa.html`, `base.html` (pie) y `core/buscar.html` (ayuda del campo); `core/catalogos.py` (`Textos.migas`), `inventario/config.py`, `inventario/models.py` (`Ubicacion.migas`); `test_files/test_iteracion_12_ayuda.py`; fixture `sin_ayuda` en `test_files/conftest.py`.
- **Tests cambiados:** los de búsqueda de las iteraciones 7 y 8 cuentan solo los resultados de la base: usan `sin_ayuda` (sus palabras, como «pinout» o «riego», también aparecen en la ayuda).
- **Revisión en navegador:** 321 páginas, 0 problemas (nuevas: ayuda, un tema, mapa y buscar en la ayuda). Capturas revisadas (claro y celular).
- **Tests:** 816 pasan (10 nuevos); un test abre cada página del mapa y cada enlace interno de la ayuda; `ruff` limpio; sin migraciones; `check --deploy` sin avisos.

### Paso 10 — Cierre

- **Verificación de punta a punta** con la imagen tal como queda: 816 tests, `ruff` (estilo y formato) limpio, sin migraciones pendientes (`archivos/0006` e `inventario/0013` aplicadas en la base real), `check --deploy` sin avisos y contenedores sanos. Desde la IP del WiFi, `/ayuda/`, `/mapa/`, `/inventario/ubicaciones/` y `/archivos/<id>/leer/` piden sesión; un POST sin sesión a la estrella se rechaza (403); un `?volver=` a otro sitio se ignora. Revisión en navegador sin problemas: 321 páginas en tres modos, más el recorrido sin JavaScript.
- **Lectura de seguridad de la iteración:**
  - Los `.md` se muestran pasando por `nh3` (sin `<script>`, atributos `on*` ni `javascript:`), con un tope de 1 MB para no trabar el servidor; `/archivos/<id>/` los sigue entregando como descarga de texto con `nosniff`.
  - `?volver=` solo acepta rutas de este sitio (`url_has_allowed_host_and_scheme` más «una sola `/` al comienzo»): no hay redirección abierta.
  - La estrella es POST con CSRF; solo imágenes con miniatura; para un componente, solo una de `fotos_elegibles` (las suyas, las que usa de otros y las de sus ubicaciones). Ubicación y componente validan su foto en `clean`.
  - Compartir fotos entre componentes no copia el archivo ni da permisos nuevos: todo sigue detrás de la sesión.
  - El visor y el texto alternativo no aflojan la CSP (sin estilos ni scripts en línea); el título va en un atributo escapado por Django. La revisión en navegador confirmó que la CSP sin `'unsafe-eval'` bloquea evaluar texto.
  - La ayuda es texto del código, no de usuarios; igual pasa por el mismo saneamiento.
- **Requisitos:** DOC-2 (los `.md` se leen formateados, D-061). El resto son mejoras de uso pedidas por el usuario (D-060, D-062 a D-068).
- **Documentos:** PRD (§12 y §13), HISTORIAL, README, ARQUITECTURA, DECISIONES y este documento.

## Resultado de la iteración

Bodega **muestra dónde están las cosas y se explica sola**. Las **ubicaciones tienen fotos** y su propia **pestaña en el inventario**, como la de componentes, con «Ver qué hay»; la ficha de un componente muestra la foto de cada caja donde está y las fotos de otros componentes que usa. Una **estrella** marca la **foto principal** de un componente, un proyecto o una ubicación, y esa es la que se ve en las listas; los proyectos tienen su portada en la lista y en el resumen. Las imágenes se abren en un **visor** sobre la página, los **`.md` se leen formateados** y el **texto alternativo se completa con el título** al subir. Editar una ubicación **vuelve a donde se venía**. Hay **ayuda** por temas, un **mapa del sitio** y el **buscador encuentra la ayuda**, con ambos al pie de cada página.

Quedaron como piezas comunes `archivos.foto_de_lista` (la marcada o la primera, para cualquier lista), `archivos.views.principal` (la estrella para cualquier dueño), `Componente.fotos_elegibles`, `core.catalogos.destino_local` (`?volver=` seguro), `static/js/visor.js` y `static/js/alternativo.js`, la parcial `archivos/parciales/titulo_archivo.html` y la ayuda en Markdown (`core/ayuda.py`, `core/textos_ayuda/`).

Conviene saber: la ayuda se actualiza a mano en el mismo paso en que algo cambia. Al editar una ubicación, las migas dicen Inventario pero el menú marca Config. Subir una foto desde la página de una ubicación pierde el `?volver=`. Pedidos y entradas no tienen estrella (no salen en listas con foto). Los desplegables de foto y portada al editar siguen, y hacen lo mismo que la estrella.

## Propuesta para la iteración siguiente

Por decisión del usuario:

- **Iteración 13 — Conectar un agente de IA (MCP).** Una API JSON en Django (`/api/…`, en el mismo contenedor) con **tokens por agente**, revocables y guardados con hash; un **historial de cada acción del agente** (cuándo, qué herramienta, qué datos, qué resultado), visible en Config; y un **servidor MCP pequeño** en Python que corre en el computador del usuario (Claude Code lo lanza al usarlo, registrado con `claude mcp add`), sin acceso a la base, solo a la API. Primero **solo lectura** (buscar, ver un componente, dónde está algo, qué hay en una ubicación, por comprar, pedidos pendientes, un proyecto y su bitácora, la ayuda); después, con un token aparte, **crear y editar sin eliminar** (anotar por comprar, una entrada de bitácora, ajustar una cantidad con motivo).
- **Iteración 14 — Etiquetas navegables:** su propia página con todo lo que la lleva, editables en Config (renombrar, fusionar, quitar las vacías), un selector buscable con crear al vuelo y editar desde la ficha.
- **Más adelante (P13): editar la ayuda desde Bodega**, con un editor de Markdown simple (ver abajo).

Preguntas para el usuario antes de empezar la 13: ¿en qué computador(es) correrá Claude Code? ¿Qué herramientas de lectura te importan más?

**Sobre el editor WYSIWYG de Markdown (P13).** Es posible y no muy complicado, con dos piezas:

1. La ayuda pasa de archivos a la base (un modelo `TemaAyuda`, con los archivos actuales como datos iniciales), para poder editarla desde Bodega.
2. El editor. Se recomienda **un área de texto con una barra de botones (negrita, título, lista, enlace, código) y vista previa al lado**, generada por el servidor con el mismo saneamiento (HTMX): es accesible con teclado y lector de pantalla, no afloja la CSP y no suma dependencias, y serviría también para la explicación y las notas de los componentes y la bitácora. Un WYSIWYG «de verdad» (Toast UI Editor, Milkdown) se vería más pulido, pero trae cientos de KB, suele chocar con la CSP estricta (estilos en línea) y su accesibilidad es irregular.
