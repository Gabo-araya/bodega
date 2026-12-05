# Iteración 2 — Formulario de componentes y adjuntos

| | |
|---|---|
| **Estado** | En curso desde el 2026-12-05 |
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
| 3 | Adjuntos en la ficha y en el formulario: subir, ver, descargar y quitar | Pendiente |
| 4 | Revisión en navegador, documentación y cierre | Pendiente |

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
