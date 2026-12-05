# Iteración 3 — Pedidos y lista "por comprar"

| | |
|---|---|
| **Estado** | En curso desde el 2026-12-05 |
| **Decisiones** | D-019, D-020, D-021 |

## Objetivo

Registrar **qué se compró, dónde, cuándo y a qué precio**, sumar lo recibido al inventario sin contarlo a mano, y anotar **qué falta comprar**.

## Pedido y evaluación

| N° | Pedido | Qué había | Dificultad |
|---|---|---|---|
| P1 | Tiendas, pedidos y sus líneas, con moneda original y CLP pagado (COM-1…3, COM-9) | Nada: "Pedidos" era una sección provisional | Media: formulario con líneas, como el de componentes |
| P2 | Recibir un pedido y sumarlo al inventario (COM-4) | Existencias cargadas a mano | Media: transacción, recepción parcial, sin doble conteo |
| P3 | Ver las compras en la ficha del componente (COM-5) y guardar el comprobante (COM-7) | Ficha y adjuntos (iteración 2) | Baja: reutiliza la parcial de adjuntos |
| P4 | Lista "por comprar", que se convierte en pedido (D-019) | Nada | Media |

## Decisiones del usuario

Respuestas a las preguntas del cierre de la iteración 2: "con tus propuestas".

1. **Tiendas iniciales:** AliExpress, Amazon y Mercado Libre → D-020.
2. **Formulario de pedidos:** como el de componentes (pedido arriba, líneas abajo) → D-020.
3. **Monedas:** CLP y USD → D-020.
4. **Pedidos antiguos:** sin importación; se cargan en el formulario → D-020.
5. **"Por comprar":** adelantada a esta iteración → D-019.

## Diseño

### Modelos (app `compras`)

| Modelo | Campos | Notas |
|---|---|---|
| `Tienda` | nombre (único), sitio web | En el admin (COM-1). Tres iniciales por migración |
| `Pedido` | tienda, vendedor, número de orden, fecha de compra, fecha de recepción, estado, moneda, envío, impuestos, total pagado en CLP, nota | Estados: pedido, en camino, recibido, con problema, cancelado. "Recibido" solo por la acción de recibir (D-021) |
| `LineaPedido` | pedido, componente, cantidad, precio unitario, enlace del producto, variante, nota; cantidad recibida y ubicación (las llena la recepción) | `PROTECT` sobre el componente |
| `PorComprar` | componente (único), cantidad, nota | D-019 |

COM-6 (calificar la compra) y COM-8 (costo unitario efectivo) quedan para después.

### Lo que no cambia

El inventario y su formulario. Las existencias que suma una recepción son filas comunes (estado "nuevo"), editables como cualquier otra.

## Plan por pasos

| Paso | Contenido | Estado |
|---|---|---|
| 1 | App `compras`: modelos, tiendas iniciales, admin, auditoría | Hecho |
| 2 | Pedidos: lista con filtros, ficha y formulario con líneas | Pendiente |
| 3 | Recibir pedido; compras en la ficha del componente; adjuntos en pedidos | Pendiente |
| 4 | Lista "por comprar": agregar desde la ficha, verla y armar un pedido con ella | Pendiente |
| 5 | Revisión en navegador, documentación y cierre | Pendiente |

## Resultado de cada paso

### Paso 1 — Modelos de compras

- **Archivos:** app `compras` (`models.py`, `admin.py`, `apps.py`, migraciones `0001` y `0002_tiendas_iniciales`); `core/settings.py` (app y auditoría de sus cuatro modelos); `test_files/test_iteracion_3_modelos.py`.
- **Modelos:** `Tienda`, `Pedido`, `LineaPedido` y `PorComprar`, como en el diseño. Montos no negativos; cantidades desde 1; enlace del producto solo `http`/`https` (`CampoURL`). `PROTECT` sobre componentes y tiendas; las líneas se borran con su pedido.
- **D-021 desde el modelo:** `ESTADOS_ELEGIBLES` excluye "recibido" (los formularios del paso 2 lo usan) y el admin muestra el estado sin dejar cambiarlo.
- **Tiendas iniciales** por migración de datos, con reversa que solo borra las que no tienen pedidos. Aplicadas en la base real: AliExpress, Amazon y Mercado Libre.
- **Lo que encontró la verificación:** `Pedido.migas()` y `get_absolute_url()` necesitan las rutas `compras:`, que llegan con las pantallas; su test pasó al paso 2.
- **Tests:** 218 pasan (15 nuevos); `ruff check .` limpio; revisión en navegador sin problemas (sin pantallas nuevas en este paso).
