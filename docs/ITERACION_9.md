# Iteración 9 — Ver y reutilizar

| | |
|---|---|
| **Estado** | En curso desde el 2026-12-05 |
| **Decisiones** | D-042, D-043, D-044, D-045 |

## Objetivo

Sacarle más provecho a lo que ya está guardado: **ver** todas las fotos de un proyecto o componente juntas, **reemplazar** un componente por un equivalente al ver qué se puede armar, **partir** un proyecto desde otro y **ver** el costo real de cada compra.

## Pedido y evaluación

| N° | Pedido | Qué había | Dificultad |
|---|---|---|---|
| P1 | Galería por proyecto y por componente (DOC-7) | Las fotos de cada dueño por separado: las del proyecto en Archivos, las de cada entrada en la entrada | Baja: juntar adjuntos de dos dueños |
| P2 | Equivalentes de un componente (CAT-8) | Nada | Media: una relación simétrica sin duplicar pares |
| P3 | Factibilidad con equivalentes (FAC-4) | `cuanto_falta`, `factibilidad` y `armables` (iteraciones 4, 7 y 8) | Media: sumar lo disponible de los equivalentes sin contarlo dos veces ni una consulta por material |
| P4 | Duplicar un proyecto (PRY-10) y proyectos relacionados (PRY-9) | Nada | Baja |
| P5 | Costo unitario efectivo a la vista (COM-8) | `proyectos/costos.precio_efectivo` (iteración 8) | Baja: mostrar lo que ya se calcula |
| P6 | Etiqueta con código QR por caja (INV-9) | Nada | — (descartado) |

## Decisiones del usuario

1. **Sin códigos QR** → D-042.
2. **Galería:** el proyecto gana una pestaña «Galería» con sus fotos y las de su bitácora; el componente amplía su sección «Fotos y documentos» → D-043.
3. **Equivalentes:** por pares marcados a mano, en ambos sentidos y sin cadenas (A≈B y B≈C no hace A≈C). En la factibilidad, un equivalente disponible **cuenta, con aviso**; reservar e instalar siguen usando el componente del material → D-044.
4. **Duplicar un proyecto:** se copian la descripción, los objetivos (sin los descartados), las tareas sin terminar y los materiales como «por revisar», sin la bitácora ni los archivos. **Relacionados:** una lista simple con nota libre, que se ve en ambos proyectos; el duplicado queda relacionado con el original → D-045.

## Diseño

- **Galería (D-043):** las imágenes del proyecto y de las entradas de su bitácora, de la más reciente a la más antigua, cada una con su título, de dónde viene (el proyecto o la entrada, con enlace) y su fecha; la miniatura lleva a la imagen completa. En el componente, «Fotos y documentos» suma las fotos de las entradas de bitácora que lo citan (BIT-4), aparte de las suyas. Sin JavaScript nuevo.
- **Equivalentes (D-044):** un modelo de pares con el menor `pk` primero (un par no se repite ni en el otro orden) y una nota opcional («mismo pinout», «3,3 V solamente»). Se marcan y se quitan en una página propia, «Equivalentes», enlazada desde la ficha, que los muestra con lo disponible de cada uno (el formulario de filas del componente supone una sola clave foránea por fila, y un par tiene dos).
- **Factibilidad (D-044):** lo que falta de un material se cubre con lo disponible de sus equivalentes directos; el material dice «falta, pero hay N de X». Lo disponible de un equivalente no se cuenta dos veces dentro del mismo proyecto.
- **Duplicar (D-045):** un botón en el Resumen que pide el nombre nuevo (POST con CSRF) y crea la copia en una transacción, en estado «Idea».
- **Lo que no cambia:** reservar, instalar, la lista de compras y el costo siguen usando el componente de cada material. El artículo exportado no muestra equivalentes ni relaciones.

## Plan por pasos

| Paso | Contenido | Estado |
|---|---|---|
| 1 | Galería del proyecto y del componente (DOC-7) | Hecho |
| 2 | Equivalentes (CAT-8) | Hecho |
| 3 | Factibilidad con equivalentes (FAC-4) | Hecho |
| 4 | Duplicar un proyecto y proyectos relacionados (PRY-10, PRY-9) | Hecho |
| 5 | Costo unitario efectivo en el pedido y en la ficha (COM-8) | Hecho |
| 6 | Revisión en navegador, documentación y cierre | Pendiente |

## Resultado de cada paso

### Paso 1 — Galería

- **Archivos:** `archivos/views.py` (`galeria(filtro)`: imágenes con su entrada y una fecha, la de la entrada o la de subida), `proyectos/views.py` (pestaña `galeria`, entre Bitácora y Archivos) y `proyectos/urls.py`, `inventario/views.py` (la ficha trae las fotos de las entradas que citan el componente); plantillas `archivos/parciales/galeria.html` (nueva), `proyectos/galeria.html` (nueva), `archivos/parciales/adjuntos.html`; `test_files/test_iteracion_9_galeria.py`; tres tests de consultas de la ficha del componente suben de a una (una consulta fija más); `test_files/revision_navegador.py` (dos páginas más).
- **Qué hace:** la pestaña «Galería» del proyecto junta sus fotos y las de las entradas de su bitácora, de la más reciente a la más antigua; cada una dice si es del proyecto o de qué entrada (con enlace) y su fecha, y la miniatura abre la imagen completa. En la ficha del componente, «Fotos y documentos» suma «Fotos de la bitácora»: las de las entradas que lo citan, con su proyecto. Las fotos se siguen gestionando donde se subieron.
- **Seguridad:** solo imágenes del proyecto o de sus entradas (test con una foto de otro proyecto); se entregan como siempre, solo con sesión. La pestaña es solo GET.
- **Revisión en navegador:** 210 páginas, 0 problemas; capturas revisadas (la galería en claro y en el celular, con las siete pestañas en tres líneas; la ficha en oscuro).
- **Tests:** 596 pasan (6 nuevos); `ruff` limpio; `check --deploy` sin avisos.

### Paso 2 — Equivalentes

- **Archivos:** `inventario/models.py` (`Equivalencia`), migración `inventario/0010`, `inventario/equivalentes.py` (nuevo: `de`, `marcar`, `quitar`), `inventario/formularios.py` (`FormularioEquivalente`), `inventario/views.py` (`equivalentes`, `quitar_equivalente`; la ficha trae los equivalentes) e `inventario/urls.py`; plantillas `inventario/equivalentes.html` (nueva), `inventario/parciales/equivalente.html` (nueva) e `inventario/componente.html`; `test_files/test_iteracion_9_equivalentes.py`; cuatro tests de consultas de la ficha suben de a una; `test_files/revision_navegador.py` (un clon del ESP32 al final de los datos, para no mover los números de las demás páginas, y la página con y sin error).
- **Qué hace:** la ficha tiene «Equivalentes», con lo disponible de cada uno y su nota, y «Editar» lleva a una página para marcar uno nuevo (solo ofrece los activos que todavía no lo son) o quitarlos.
- **Reglas:** el par vale en ambos sentidos y se guarda una vez; la base rechaza un par repetido, desordenado o de un componente consigo mismo (test). Sin cadenas (test). Quitar es por POST y solo un par del componente de la URL (desde otro, 404).
- **Revisión en navegador:** 216 páginas, 0 problemas; capturas revisadas (la página en claro, el error en el celular, la ficha en oscuro). Faltaban las migas hasta el componente: se agregaron, con un test. El clon de los datos de prueba no lleva «ESP32» en el nombre, porque la prueba de búsqueda con HTMX espera un solo resultado.
- **Tests:** 606 pasan (8 nuevos); `ruff` limpio; migración aplicada en la base real; `check --deploy` sin avisos.

### Paso 3 — Factibilidad con equivalentes

- **Archivos:** `inventario/equivalentes.py` (`mapa`: los equivalentes de muchos componentes en una consulta), `proyectos/servicios.py` (`_cubrir`, `_con_equivalentes`, `Factibilidad` con `faltan` y `cubiertos`; `Faltante` con `cubierto` y `sin_equivalentes`; `factibilidad` y `cuanto_falta` los usan, y con ellas `armables`, el filtro «Con lo disponible» y el inicio), `templates/proyectos/materiales.html`; `test_files/test_iteracion_9_factibilidad.py`; `test_iteracion_8_factibilidad.py` (una consulta más por cálculo); `test_files/revision_navegador.py` (un tercer proyecto que se arma con el clon, y su pestaña Materiales).
- **Qué hace:** lo que falta de un material se cubre con lo que sobra de sus equivalentes directos. La pestaña Materiales dice «Se puede armar…, contando los equivalentes» y, en «Con equivalentes», cuánto falta de cada componente y cuánto hay de cada equivalente, con un enlace a Editar materiales para cambiarlo. Si ni así alcanza, la advertencia dice lo que falta y que los equivalentes cubren parte.
- **Reglas:** un equivalente aporta lo que le sobra después de lo que el mismo proyecto necesita de él, y lo que aporta a un componente no se lo aporta a otro (test). Lo reservado en otros proyectos no está disponible (test). Sin cadenas (test). El reparto va en orden de `pk`: es predecible, pero no busca el mejor reparto posible cuando varios componentes comparten equivalentes.
- **Lo que no cambia:** reservar, instalar, la lista de compras y el costo siguen usando el componente del material.
- **Revisión en navegador:** 219 páginas, 0 problemas; capturas revisadas (Materiales con equivalentes en claro y en el celular).
- **Tests:** 615 pasan (9 nuevos); `ruff` limpio; `check --deploy` sin avisos.

### Paso 4 — Duplicar y relacionar proyectos

- **Archivos:** `core/pares.py` (nuevo: `Pares`, `FormularioPar` y las vistas `editar` y `quitar` de pares simétricos con nota) y `templates/core/pares.html` (nueva), que ahora usan también los equivalentes del paso 2 (`inventario/equivalentes.py`, `inventario/views.py`, `inventario/parciales/equivalente.html`; se quitaron `FormularioEquivalente` e `inventario/equivalentes.html`); `proyectos/models.py` (`Relacion`), migración `proyectos/0004`, `proyectos/servicios.py` (`duplicar`, `relacionados`), `proyectos/formularios.py` (`FormularioDuplicar`), `proyectos/views.py` (`duplicar`, `relacionados`, `quitar_relacionado`; el Resumen trae los relacionados) y `proyectos/urls.py`; plantillas `proyectos/duplicar.html` (nueva), `proyectos/parciales/relacionado.html` (nueva), `proyectos/parciales/cabecera.html` (botón «Duplicar») y `proyectos/proyecto.html`; `test_files/test_iteracion_9_duplicar.py`; `test_iteracion_9_equivalentes.py` (el campo se llama `otro`); `test_iteracion_8_costo.py` (una consulta más en el Resumen); `test_files/revision_navegador.py` (el riego relacionado con el sensor, dos páginas y el error de nombre repetido).
- **Qué hace:** «Duplicar», junto a «Editar» en todas las pestañas, pide el nombre del proyecto nuevo (propone «… (copia)») y explica qué se copia. La copia queda en «Idea» y relacionada con el original. El Resumen tiene «Relacionados», con el estado y la nota de cada uno, y «Editar» lleva a la página para relacionar o quitar.
- **Qué se copia:** el resumen, la descripción, el repositorio, las etiquetas, los objetivos que no se descartaron (como pendientes, sin «cómo resultó»), las tareas sin terminar (como pendientes, con su objetivo de la copia) y todos los materiales como considerados. No se copian la bitácora, los archivos ni la portada.
- **Reglas:** todo o nada (test que falla a mitad de camino); el inventario no cambia (test); el nombre no puede repetirse, sin distinguir mayúsculas. Los pares de proyectos siguen las mismas reglas que los equivalentes: la base rechaza repetidos y desordenados, y quitar es por POST y solo de un par propio.
- **Revisión en navegador:** 228 páginas, 0 problemas; capturas revisadas (el Resumen con «Relacionados» en claro, el error de nombre en el celular, la página de relacionados en oscuro).
- **Tests:** 628 pasan (11 nuevos); `ruff` limpio; migración aplicada en la base real; `check --deploy` sin avisos.

### Paso 5 — Costo unitario efectivo a la vista

- **Archivos:** `compras/costos.py` (nuevo: `precio_efectivo`, `con_subtotal_del_pedido` y `pesos`, que estaban en `proyectos/costos.py`: así `compras` no depende de `proyectos`), `proyectos/costos.py` (los usa desde ahí), `compras/templatetags/compras.py` (filtro `costo_efectivo`), `inventario/views.py` (las compras de la ficha traen el subtotal de su pedido, en la misma consulta); plantillas `compras/parciales/costo_efectivo.html` (nueva), `compras/parciales/lineas.html` y `compras/parciales/compras_de_componente.html`; `test_files/test_iteracion_9_costo_efectivo.py`.
- **Qué hace:** bajo el precio unitario de cada línea del pedido, y de cada compra en la ficha del componente, dice «$ 2.194 todo incluido»: cuánto costó cada unidad en pesos, con su parte del envío y los impuestos. Si es igual al precio (un pedido en pesos sin envío ni impuestos), no se repite; en un pedido en dólares sin lo pagado en pesos no se inventa (test). El texto de la tabla lo explica.
- **Revisión en navegador:** 228 páginas, 0 problemas; capturas revisadas (el pedido en dólares en claro y en el celular; en el celular el texto no se dejaba partir y apretaba la columna del componente: ahora se parte).
- **Tests:** 635 pasan (6 nuevos); `ruff` limpio; `check --deploy` sin avisos.
