# Iteración 1 — Catálogo e inventario

| | |
|---|---|
| **Estado** | En curso desde el 2026-12-05 |
| **Decisiones** | D-014, D-015 |

## Objetivo

Saber **qué componentes hay y dónde están**: un catálogo de componentes con su descripción y especificaciones, las existencias por ubicación, y una lista con búsqueda y una ficha para consultarlo rápido.

## Pedido y evaluación

| N° | Pedido | Qué había | Dificultad |
|---|---|---|---|
| P1 | Cargar las categorías iniciales propuestas al cerrar la iteración 0 | Nada | Baja: una migración de datos |
| P2 | Seguir con la iteración 1 del PRD: CAT-1…3, CAT-9, INV-1…4, INV-6 | El esqueleto de la iteración 0 y la sección "Inventario" provisional | Media |

Las preguntas sobre las ubicaciones y la carga inicial quedaron sin respuesta. Se supone: **ubicaciones creadas por el usuario en el admin**, en los niveles que quiera, sin ubicaciones de partida, y **carga a mano**. Ambos supuestos se pueden cambiar sin rehacer nada.

## Decisiones del usuario

- Cargar las categorías iniciales propuestas (pregunta 1 de la iteración 0).

Decisiones tomadas por el asistente siguiendo los principios del proyecto, que el usuario puede revertir:

- **D-014:** en esta iteración, los componentes y las existencias **se crean y editan en el admin** de Django ("Admin primero"). Las pantallas a medida son para **consultar**: la lista con búsqueda y la ficha, que tiene un enlace para editar.
- **D-015:** el **disponible** de un componente suma las existencias en estado nuevo y usado. Las dañadas y las guardadas para repuesto se muestran, pero no cuentan como disponibles.

## Diseño

### Modelos (app `inventario`)

| Modelo | Campos | Notas |
|---|---|---|
| `Categoria` | nombre, padre, orden | Jerárquica. Nombre único entre hermanas |
| `Ubicacion` | nombre, padre, descripcion, orden | Jerárquica, igual que `Categoria` (base abstracta común) |
| `Componente` | nombre, categoria, fabricante, modelo, resumen, explicacion (Markdown), notas, activo | Desactivar en vez de borrar (CAT-9) |
| `Especificacion` | componente, nombre, valor, unidad, orden | Pares nombre–valor–unidad (CAT-3) |
| `Enlace` | componente, titulo, url | Solo `http` y `https` (CAT-6, SEG-3) |
| `Existencia` | componente, ubicacion, estado, cantidad, nota | Una fila por componente + ubicación + estado (D-001) |

Relaciones con historial con `PROTECT`: no se borra una categoría con componentes, ni una ubicación o un componente con existencias.

### Lo que no cambia

El login, el menú y la seguridad de la iteración 0. Las demás secciones siguen siendo provisionales.

## Plan por pasos

| Paso | Contenido | Estado |
|---|---|---|
| 1 | App `inventario`: modelos, admin, auditoría y categorías iniciales | Hecho |
| 2 | `core/htmx.py` y `core/listas.py`; lista de inventario con búsqueda, filtros y paginación (HTMX) | Pendiente |
| 3 | Ficha del componente, con su explicación en Markdown sanitizado (adelanta SEG-2) | Pendiente |
| 4 | Revisión en navegador, documentación y cierre | Pendiente |

## Resultado de cada paso

### Paso 1 — Modelos, admin y categorías iniciales

- **Archivos:** app `inventario` (`models.py`, `admin.py`, `apps.py`, migraciones `0001_initial`, `0002_categorias_iniciales` y `0003_enlace_campo_url`); `core/models.py` (`CampoURL`); `core/settings.py` (app y auditoría); `test_files/test_iteracion_1_inventario.py`.
- **Modelos:** `Categoria` y `Ubicacion` comparten la base abstracta `Jerarquia` (ruta "Estante A › Caja 1", sin ciclos y con nombre único entre hermanas, también en el primer nivel). `Componente` tiene `ComponenteQuerySet` con `activos()` y `con_cantidades()` (total y disponible, D-015). `Existencia` es única por componente + ubicación + estado.
- **`CampoURL`** en `core/models.py`: solo `http` y `https` (SEG-3), y si se escribe sin esquema se completa con `https://`. Reemplaza al ajuste `FORMS_URLFIELD_ASSUME_HTTPS`, que Django 5.2 marca como obsoleto. De ahí la migración `0003`.
- **Admin (D-014):** categorías y ubicaciones con su ruta y búsqueda. El componente se edita en una sola página, con sus especificaciones, existencias y enlaces en línea, y la lista muestra el disponible. Hay además una lista de todas las existencias para ver qué hay en cada caja.
- **Categorías iniciales:** 16 categorías con 69 subcategorías (85 en total), en una migración de datos. Se cambian en el admin.
- **Auditoría:** los seis modelos.
- **Base real:** migraciones aplicadas dentro del contenedor.
- **Tests:** 70 pasan (22 nuevos); `ruff check .` limpio; `check --deploy` sin avisos nuevos; revisión en navegador sin problemas.
