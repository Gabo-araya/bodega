# Iteración 2 — Formulario de componentes y adjuntos

| | |
|---|---|
| **Estado** | Cerrada (2026-12-05 – 2026-12-05) |
| **Decisiones** | D-016, D-017, D-018 |

## Objetivo

Cargar componentes desde un **formulario propio**, más cómodo que el admin, y asociarles **fotos, datasheets, manuales y diagramas** guardados de forma segura.

## Pedido y evaluación

| N° | Pedido | Qué había | Dificultad |
|---|---|---|---|
| P1 | Un formulario propio para cargar componentes en lugar del admin | Carga en el admin (D-014), con especificaciones, existencias y enlaces en línea | Media: tres *formsets* accesibles y sin JavaScript |
| P2 | Adjuntos de hasta 50 MB, con los formatos propuestos (PRD §5.7) | Nada | Media-alta: validación por contenido, imágenes sin EXIF, entrega con sesión |

## Decisiones del usuario

Respuestas a las preguntas del cierre de la iteración 1:

1. **Tamaño máximo:** 50 MB por archivo (se propusieron 20 MB) → D-017.
2. **Formatos:** los propuestos → D-017.
3. **Fotos desde el celular:** "con tus propuestas"; se propone no forzar la cámara → D-018.
4. **Carga de componentes:** formulario propio en lugar del admin → D-016, que reemplaza a D-014.

## Diseño

### Formulario de componentes (D-016)

- `/inventario/nuevo/` y `/inventario/<id>/editar/`: datos del componente y tres secciones de filas (especificaciones, existencias y enlaces), cada fila con "Quitar".
- **Sin JavaScript:** filas vacías de sobra; "Guardar y seguir editando" vuelve al formulario con filas nuevas.
- **Todo o nada:** si alguna fila tiene un error, no se guarda nada y el resumen al inicio lleva a cada sección con errores.
- Entrada acotada: como máximo 50 filas por sección.

### Adjuntos (D-005, D-017)

- App `archivos`, modelo `Adjunto`: archivo, miniatura, título, tipo, texto alternativo y "publicable". Por ahora su único dueño posible es un **componente**; D-005 suma una clave foránea por cada dueño nuevo (proyecto, entrada de bitácora, pedido) cuando esos modelos existan, con la restricción "exactamente uno".
- Validación por contenido, imágenes reprocesadas sin EXIF, nombre en disco generado, entrega solo con sesión, SVG solo como descarga.

### Lo que no cambia

La lista y la ficha del inventario; el admin sigue disponible para todo.

## Plan por pasos

| Paso | Contenido | Estado |
|---|---|---|
| 1 | Formulario propio de componentes, con especificaciones, existencias y enlaces | Hecho |
| 2 | App `archivos`: modelo `Adjunto`, validación por contenido, imágenes sin EXIF y miniaturas, entrega con sesión | Hecho |
| 3 | Adjuntos en la ficha: subir, ver, descargar, editar y quitar | Hecho |
| 4 | Revisión en navegador, documentación y cierre | Hecho |

## Resultado de cada paso

### Paso 1 — Formulario propio de componentes

- **Archivos:** `inventario/formularios.py` (formulario del componente, tres *formsets* y `SECCIONES`), `inventario/views.py` (`editar_componente`), `inventario/urls.py` (`nuevo`, `editar`), `inventario/admin.py` (comentario), `templates/inventario/editar.html`, `templates/parciales/campo.html` (casillas), `templates/parciales/resumen_errores.html` (secciones con errores, `alert-link`); la lista, la ficha y el inventario vacío llevan al formulario; `test_files/test_iteracion_2_formulario.py` y `revision_navegador.py`.
- **Cómo funciona:** categorías y ubicaciones con su ruta completa, en orden de árbol. Filas vacías de sobra (3 especificaciones, 2 existencias, 2 enlaces), cada fila en su `fieldset` con su número; "Eliminar" solo en filas guardadas. Una sola ayuda por sección, no repetida en cada fila. "Guardar y seguir editando" vuelve con filas vacías nuevas. Si no hay ubicaciones, la sección lo dice y enlaza al admin para crearlas.
- **Todo o nada:** se validan el componente y todas las filas a la vez (se ven todos los errores) y se guarda en una transacción. El resumen de errores enlaza a cada campo y a cada sección con errores; cada error va junto a su campo.
- **Entrada acotada:** máximo 50 filas por sección (`validate_max` y `absolute_max`); existencia repetida (misma ubicación y estado) rechazada; enlaces solo `http`/`https`.
- **Auditoría:** cada cambio queda con su autor.
- **Lo que encontró la revisión:** axe marcó contraste bajo en los enlaces del resumen de errores sobre el fondo rojo claro de la alerta: ahora usan `alert-link`. En las capturas, la ayuda repetida en cada fila alargaba mucho el formulario: pasó a una línea por sección.
- **Tests:** 142 pasan (17 nuevos); `ruff check .` limpio; revisión en navegador sin problemas (48 páginas en tres modos, incluido el formulario con errores, y la creación de un componente sin JavaScript).

### Paso 2 — Base de los adjuntos

- **Archivos:** app `archivos` (`revision.py`, `servicios.py`, `models.py`, `views.py`, `urls.py`, `admin.py`, migración `0001`); `requirements.txt` (Pillow 13.0.0); `core/settings.py` (`ADJUNTOS_TAMANO_MAXIMO`, permisos en `STORAGES['default']`, auditoría de `archivos.adjunto`); `core/urls.py`; `Dockerfile` (`--timeout 120`); `test_files/conftest.py` (adjuntos de los tests en una carpeta temporal) y `test_files/test_iteracion_2_adjuntos.py`.
- **Revisión por contenido** (`archivos/revision.py`, Python puro): imágenes JPG, PNG y WebP abiertas y vueltas a guardar con Pillow (sin EXIF ni GPS, orientación aplicada, máximo 4096 px, miniatura WebP de 480 px; la extensión guardada es la del contenido real); PDF por su firma `%PDF-`; `.zip` y `.fzz` por la firma ZIP; `.ino`, `.py`, `.txt`, `.kicad_*` y `.svg` como texto UTF-8 sin bytes nulos (el SVG además debe contener `<svg`). Rechazados: otras extensiones, contenido que no coincide, GIF con nombre de PNG, archivos vacíos, más de 50 MB e imágenes de más de 80 MP.
- **Guardado** (`crear_adjunto`): valida los datos antes de escribir en el disco y, si algo falla después, borra lo escrito: no quedan archivos huérfanos. Nombre en disco generado, permisos 640/750.
- **Entrega:** `/archivos/<id>/` muestra imágenes y PDF y descarga todo lo demás (SVG incluido); `/descargar/` siempre descarga; `/miniatura/`. Siempre con sesión y `no-store`; el nombre de descarga se arma desde el título.
- **Admin:** lista y corrige los datos de los adjuntos; no sube archivos (no pasaría por la revisión) y enlaza al archivo por la vista con sesión.
- **Gunicorn:** `--timeout 120`, para que una subida de 50 MB por WiFi no se corte. Las subidas grandes pasan por `/tmp` (tmpfs del contenedor).
- **Lo que encontró la verificación:** con `FILE_UPLOAD_PERMISSIONS` en `settings.py`, el contenedor no arrancaba: `collectstatic` (como root, al construir la imagen) dejaba `staticfiles/` sin permiso de lectura para el usuario `app`. Los permisos pasaron a `STORAGES['default']`, que solo alcanza a los adjuntos; quedó en los problemas comunes de OPERACION.md. Una prueba real dentro del contenedor guardó y borró un adjunto: permisos 640/750, dueño `gabo` en el equipo (el respaldo de `data/media` no necesita `sudo`).
- **Todavía no se ve en pantalla:** subir, ver y quitar adjuntos desde la ficha es el paso 3.
- **Tests:** 182 pasan (40 nuevos); `ruff check .` limpio; `check --deploy` sin avisos; revisión en navegador sin problemas (sin pantallas nuevas en este paso).

### Paso 3 — Adjuntos en la ficha

- **Archivos:** `archivos/subidas.py` (corte por tamaño), `archivos/formularios.py`, `archivos/views.py` (`subir`, `editar`, `quitar`, `contexto_adjuntos`), `archivos/urls.py`, `archivos/servicios.py` (acepta la revisión ya hecha), `archivos/models.py` (`dueno`, `url_dueno`), `inventario/models.py` (`migas`), `inventario/views.py` (`agregar_adjunto`; la ficha trae los adjuntos), `inventario/urls.py`; plantillas `archivos/formulario.html`, `quitar.html`, `parciales/adjuntos.html`, `parciales/acciones.html` y `parciales/migas.html` (la ruta de navegación de la ficha y del formulario de componentes pasó a esta parcial); `static/css/bodega.css` (`.adjunto-miniatura`); `core/settings.py` (`FILE_UPLOAD_HANDLERS`); `Dockerfile` (`--no-control-socket`); `test_files/ajustes_revision.py` (adjuntos en una carpeta temporal), `revision_navegador.py` y `test_iteracion_2_interfaz_adjuntos.py`.
- **En la ficha**, sección "Fotos y documentos": galería de miniaturas (cada una enlaza a la imagen completa y lleva su texto alternativo) y tabla de documentos con tipo y tamaño; el PDF se abre, el resto se descarga. Cada adjunto: descargar, editar, quitar.
- **Subir:** el campo acepta `image/*` y las extensiones de D-017, así que el celular ofrece cámara o galería (D-018). Texto alternativo obligatorio si el contenido es una imagen (ACC-3), también al editar. Si hay errores, un aviso explica que hay que volver a elegir el archivo (el navegador no lo conserva).
- **Corte por tamaño:** `LimiteDeTamano` cuenta los bytes mientras llegan; al pasar de 50 MB descarta el resto de ese archivo sin escribirlo, conserva los demás campos y el formulario dice "El archivo pesa más de 50 MB".
- **Editar** cambia título, tipo, texto alternativo y "publicable"; el archivo no (se quita y se sube otro). **Quitar** pide confirmación, ofrece descargarlo antes y borra el archivo del disco.
- **Prueba real en el contenedor** (por `http://192.168.1.4:8001`, a través de Gunicorn): un PDF de 49 MB se guardó; uno de 51 MB se rechazó en 0,1 s con el mensaje y sin dejar nada en `/tmp`; el contenedor quedó en 165 MiB. Los datos de prueba (componente, adjunto, sesión) se borraron.
- **Lo que encontró la revisión:** en el celular, el título "Agregar archivo a «…»" ocupaba tres líneas y repetía la ruta de navegación: quedó en "Agregar archivo" (el componente sigue en la ruta y en el título de la pestaña). En los logs, Gunicorn 27 registraba un `ERROR` en cada arranque al intentar crear un *socket* de control en `/home/app` (solo lectura); no se usa y quedó desactivado.
- **Tests:** 203 pasan (16 nuevos); `ruff check .` limpio; `check --deploy` sin avisos; revisión en navegador sin problemas (60 páginas en tres modos, incluida la subida con errores, y una foto subida sin JavaScript que se ve en la ficha).

### Paso 4 — Cierre

- **Verificación de punta a punta**, con la imagen tal como queda: 203 tests, `ruff` (estilo y formato) limpio, sin migraciones pendientes, `check --deploy` sin avisos, contenedores sanos. Desde la IP del WiFi: `/salud/` responde, un adjunto sin sesión lleva al login y `/media/` no existe. Revisión en navegador sin problemas (60 páginas en tres modos y el recorrido sin JavaScript).
- **Riesgo aceptado nuevo** en DECISIONES.md: los PDF se muestran en el navegador y pueden traer JavaScript, que ejecuta el visor aislado.
- **Documentos:** PRD (§12 y §13: SEG-4, ACC-3, CAT-5, DOC-2, DOC-3, DOC-5 y DOC-6 hechos; DOC-1 parcial), HISTORIAL, README y este documento.

## Resultado de la iteración

Los componentes se cargan en un **formulario propio** de una sola página, sin pasar por el admin, y cada uno tiene sus **fotos y documentos**: el celular puede sacar la foto y subirla directo. Cada archivo se revisa por su contenido, las fotos pierden la ubicación GPS, nada se entrega sin sesión y un archivo demasiado grande se corta antes de ocupar memoria. Quedaron como piezas comunes `archivos.views.subir` y la parcial de adjuntos (listas para proyectos, bitácora y pedidos), `parciales/migas.html` y el patrón de formulario con *formsets* "todo o nada".

## Propuesta para la iteración siguiente

**Iteración 3 — Pedidos** (PRD §12): tiendas, pedidos con sus líneas (componente, cantidad, precio, URL del producto, variante), montos en la moneda original y el monto en CLP pagado (D-003), y **"recibir pedido"**, que suma las líneas al inventario en la ubicación que se indique. La ficha de cada componente mostrará sus compras: dónde, cuándo, a qué precio y el enlace para volver a comprarlo. Requisitos COM-1…5 y COM-9.

Preguntas para el usuario antes de empezar:

1. **Tiendas iniciales:** se propone cargar AliExpress, Amazon y Mercado Libre, y agregar las demás en el admin. ¿Alguna tienda local que uses seguido?
2. **Formulario de pedidos:** se propone el mismo estilo que el de componentes (D-016): el pedido arriba y sus líneas abajo, en una sola página. ¿Te sirve?
3. **Monedas:** se proponen CLP y USD (AliExpress y Amazon suelen cobrar en dólares). ¿Usas otra?
4. **Pedidos antiguos:** ¿quieres cargar compras pasadas? Si son muchas y tienes una planilla o el historial de AliExpress, se puede pensar en importarlas; si son pocas, alcanza con el formulario.
5. **"¿Qué me falta comprar?":** en el plan, la lista de compras llega con los proyectos (iteración 4), porque sale de lo que piden los proyectos menos lo que hay. Mientras tanto, se podría agregar a la iteración 3 una lista simple de **"por comprar"** (componente, cantidad, nota), que luego se convierte en pedido. ¿La quieres ahora o esperas a los proyectos?

Para revisar a mano, porque la revisión automática no lo cubre: abrir un **PDF** desde la notebook o el celular (en Chrome, el navegador sin pantalla de las pruebas lo descarga en vez de mostrarlo), y **subir una foto desde el celular** para ver cuánto tarda por WiFi.

Ideas para más adelante, sin iteración asignada:

- **Respaldo automático** semanal con un `systemd timer` (OPE-1 está parcial). Ahora que hay fotos y manuales, `data/media` pesa más y vale más respaldarlo.
- **Etiquetas QR** para las cajas (INV-9).
- **Diagramas Mermaid** en la explicación (DOC-4).
