# Decisiones

Las decisiones vigentes del proyecto. Ante una diferencia con el [PRD](PRD-bodega.md), manda este registro. Los números no se reutilizan: una decisión que reemplaza a otra lo dice, y las descartadas se quitan dejando el salto (ver [metodología §4.2](metodologia.md)).

## Decisiones de diseño

| N° | Fecha | Decisión | Motivo | Consecuencias |
|---|---|---|---|---|
| D-001 | 2026-12-05 | El inventario se lleva **por cantidad** (tengo 10 resistencias), no por unidad individual | Es lo simple y cubre casi todos los componentes de un taller casero | `Existencia` guarda componente, ubicación, estado y cantidad. Si un componente llega a necesitar historia propia (un microcontrolador con número de serie), se puede sumar el seguimiento por unidad solo en las categorías que se marquen |
| D-002 | 2026-12-05 | Un material de un proyecto pasa por tres situaciones: *considerado*, *asignado* e *instalado*. **Solo *instalado* descuenta** del inventario | Una pieza considerada o asignada sigue en su caja; una instalada ya no vuelve | Disponible = existencias − asignado (calculado). Pasar a *instalado* genera un `AjusteInventario`. Desmontar un proyecto lo devuelve con otro ajuste (PRY-8) |
| D-003 | 2026-12-05 | Los montos se guardan en la **moneda original** de la boleta y, aparte, el **total en CLP realmente pagado**, ingresado a mano | AliExpress cobra en USD o CLP según el día y la tarjeta agrega cargos. Lo que importa es lo que se pagó, y así no se depende de un servicio externo de tasas | `Pedido.total_clp`. El costo de un proyecto (PRY-6) y el costo unitario efectivo (COM-8) se calculan en CLP, prorrateando ese total. Sin peticiones salientes |
| D-004 | 2026-12-05 | Los diagramas se guardan como **adjuntos** (imagen, PDF, Fritzing, KiCad). **Mermaid** dentro del Markdown llega en una iteración posterior | Para circuitos se usan herramientas especializadas; Mermaid sirve para flujos y estados, pero no es urgente | DOC-4 queda para después. Cuando llegue, Mermaid se sirve desde `static/vendor/`, verificado por hash y compatible con la CSP |
| D-005 | 2026-12-05 | `Adjunto` tiene **cuatro claves foráneas opcionales** (componente, proyecto, entrada de bitácora, pedido) y una restricción de base de datos que exige **exactamente una** | Integridad referencial real en PostgreSQL, `PROTECT` funciona y las consultas son simples. Una relación genérica (`GenericForeignKey`) no tiene nada de eso | Sumar un nuevo dueño de adjuntos significa una columna y una migración más |
| D-006 | 2026-12-05 | Las etiquetas son un **modelo `Etiqueta` propio**, sin `django-taggit` | Son pocas líneas de código y se evita una dependencia | `Etiqueta` compartida por componentes y proyectos, con `ManyToManyField` |
| D-007 | 2026-12-05 | El sistema corre **solo en el equipo personal de la casa** | Es una herramienta para proyectos caseros; nada necesita salir del equipo | El puerto `8000` se publica solo en `127.0.0.1`. Sin HTTPS, proxy ni HSTS (`DJANGO_HTTPS=False`). `APP_RESTART=unless-stopped` para que arranque con el equipo. El respaldo va a **otro disco**. En vez de `PRODUCCION.md` hay un `OPERACION.md` con arranque, respaldo y restauración. Si algún día se quiere usar desde el celular o desde otro equipo, se reevalúa |
| D-008 | 2026-12-05 | El proyecto se llama **Bodega** | Es el nombre de la carpeta y describe el uso | Proyecto de Compose `bodega`, imagen `bodega-web`, base `bodega` y base de pruebas `bodega_pruebas` |
| D-009 | 2026-12-05 | La **lista de compras** (FAC-6) es un requisito imprescindible, y la cantidad mínima por componente (INV-7) sube a importante | El usuario quiere saber qué le falta comprar y qué tiene, porque los componentes son pequeños y la memoria es frágil | La lista se calcula (no se guarda) desde los materiales de los proyectos activos y las cantidades mínimas. Llega en la iteración 4, junto con la factibilidad |
| D-010 | 2026-12-05 | **Sin contenedor `worker`** en la primera versión | Con un solo usuario, las miniaturas y las exportaciones toman menos de un segundo y pueden hacerse en la misma petición | `compose.yaml` solo con `db` y `web`. Se agrega el `worker` si medir demuestra que hace falta |

## Vistas públicas

| Vista | Motivo |
|---|---|
| `/entrar/` | Login |
| `/salud/` | Health check de Docker; no entrega detalles internos |

## Riesgos aceptados

| Riesgo | Mitigación | Cuándo reevaluar |
|---|---|---|
| Un solo equipo: si se pierde o falla el disco, se pierde todo | Respaldo de la base (`pg_dump`) y de `data/media` a otro disco, con restauración de prueba | Si cambia D-007 |
| Sin HTTPS | El puerto solo escucha en `127.0.0.1`; el tráfico no sale del equipo | Si el sistema se abre a la red de la casa o a internet |
