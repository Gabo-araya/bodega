# Iteración 10 — Terminar lo pendiente

| | |
|---|---|
| **Estado** | En curso desde el 2026-12-06 |
| **Decisiones** | D-046, D-047, D-048 |

## Objetivo

Cerrar lo que queda del PRD: que un mismo datasheet sirva a varios componentes sin subirlo dos veces, y anotar dónde y cuándo se publicó el artículo de un proyecto.

## Pedido y evaluación

| N° | Pedido | Qué había | Dificultad |
|---|---|---|---|
| P1 | Un documento para varios componentes (DOC-8) | Cada adjunto tiene un solo dueño (D-005) | Baja: una relación más, sin tocar el dueño |
| P2 | Registrar la publicación (BLG-5) | La pestaña Artículo, con la vista previa y la exportación | Baja |
| P3 | En qué ideas se podría usar un componente (FAC-5) | «En proyectos» en la ficha | — (descartado) |
| P4 | Diagramas con la paleta de Bodega | Los temas neutro y oscuro de Mermaid (D-041) | — (descartado) |

## Decisiones del usuario

1. **Datasheet compartido:** se elige el documento de otro componente, sin una biblioteca aparte → D-046.
2. **Publicación:** basta con una URL (y su fecha) → D-047.
3. **Sin sugerencias** de en qué ideas se podría usar un componente, y **los diagramas siguen con los colores de Mermaid** → D-048.

## Diseño

- **Documento compartido (D-046):** el documento sigue siendo del componente que lo subió (D-005 no cambia). Otro componente lo **usa** por una relación muchos a muchos; en su ficha aparece entre sus documentos, con «de <componente>» y un enlace. Se eligen y se sueltan en una página propia, «Documentos de otros componentes», enlazada desde «Fotos y documentos». Solo documentos de componentes, no fotos. Quitar el documento en su dueño lo quita de todos: la confirmación dice cuáles lo usan. No se pidió qué pasa al quitarlo; se eligió lo que no deja documentos sin dueño.
- **Publicación (D-047):** dos campos opcionales del proyecto, la URL (con la misma revisión que los demás enlaces) y la fecha, que se anotan en la pestaña Artículo y se ven en el Resumen.

## Plan por pasos

| Paso | Contenido | Estado |
|---|---|---|
| 1 | Un documento para varios componentes (DOC-8) | Hecho |
| 2 | Registrar la publicación (BLG-5) | Pendiente |
| 3 | Revisión en navegador, documentación y cierre | Pendiente |

## Resultado de cada paso

### Paso 1 — Un documento para varios componentes

- **Archivos:** `inventario/models.py` (`Componente.documentos_compartidos`), migración `inventario/0011`, `inventario/documentos.py` (nuevo: `de`, los propios y los compartidos en una consulta; `disponibles`), `inventario/formularios.py` (`FormularioDocumento`), `inventario/views.py` (`documentos`, `soltar_documento`; la ficha trae los compartidos) e `inventario/urls.py`, `archivos/views.py` (`contexto_adjuntos` acepta los compartidos; `quitar` dice quién más lo usa); plantillas `inventario/documentos.html` (nueva), `archivos/parciales/adjuntos.html` y `archivos/quitar.html`; `test_files/test_iteracion_10_documentos.py`; `test_files/revision_navegador.py` (el clon del ESP32 usa su datasheet; la ficha del clon, la página, su error y la confirmación de quitar).
- **Qué hace:** en «Fotos y documentos» de la ficha, «Usar uno de otro componente» lleva a una página que lista los que ya usa (con «Dejar de usar») y ofrece los documentos de los demás componentes, cada uno con el nombre de su dueño. En la ficha, el compartido aparece entre los documentos con «De <componente>» y solo se descarga.
- **Reglas:** solo documentos de otros componentes, no fotos ni los propios, y no dos veces (lo enviado a mano tampoco se acepta: test). Se edita y se quita solo en su dueño; quitarlo lo quita de todos y la confirmación dice cuáles lo usan (test). «Dejar de usar» es por POST y solo suelta un documento que el componente usa (otro, 404); el archivo sigue en su dueño.
- **Consultas:** la ficha trae los propios y los compartidos en la misma consulta que antes traía los propios: ningún test de consultas cambió.
- **Revisión en navegador:** 240 páginas, 0 problemas; capturas revisadas (la página en claro, la ficha del clon en el celular, la confirmación de quitar en oscuro). Si ya no quedaban documentos por elegir, un envío a mano no mostraba su error: ahora el formulario aparece cuando hay errores (test).
- **Tests:** 645 pasan (10 nuevos); `ruff` limpio; migración aplicada en la base real; `check --deploy` sin avisos.
