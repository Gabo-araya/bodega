# PRD — Bodega: inventario de electrónica y bitácora de proyectos DIY

| | |
|---|---|
| **Estado** | Aprobado por el usuario el 2026-12-05 (decisiones D-001 a D-087) |
| **Fecha** | 2026-12-05 |
| **Dueño del producto** | El usuario |
| **Metodología** | [`docs/metodologia.md`](metodologia.md) |
| **Stack** | Docker + Django 5.2 + PostgreSQL 17 + HTMX 2 + Bootstrap 5 (ver metodología §2) |

> Los requisitos tienen un código (`INV-1`, `PRY-3`…) para citarlos desde las iteraciones, las decisiones y el código. Su estado está en la [sección 13](#13-estado-de-los-requisitos). Ante una diferencia con este documento, manda `docs/DECISIONES.md` (metodología §4.2).

---

## 1. Visión

Un sistema personal para saber **qué componentes electrónicos tengo, dónde están, de dónde salieron y cuánto costaron**, y para llevar la **memoria de mis proyectos DIY**: qué quería lograr, qué hice, qué falló, qué funcionó y con qué piezas. Con esa memoria, más adelante, escribir artículos para un blog personal.

Los componentes son pequeños y la memoria es frágil: el sistema es **la memoria externa del taller**. Responde cuatro preguntas:

1. **¿Qué tengo y dónde está?** — Inventario de componentes con su descripción, especificaciones, manuales, imágenes y ubicación física.
2. **¿Qué me falta comprar?** — Una lista de compras que junta lo que falta para los proyectos y lo que se está acabando.
3. **¿Qué puedo hacer con lo que tengo?** — Proyectos e ideas cuya lista de componentes se compara con el inventario.
4. **¿Qué aprendí?** — Una bitácora por proyecto, con errores y aciertos, lista para convertirse en un artículo.

Corre en un equipo de la casa (el M720q) y se usa desde cualquier equipo de la **red de la casa**, como la notebook (D-012), para proyectos caseros.

## 2. Principios del producto

| Principio | En la práctica |
|---|---|
| **Memoria, no gestión** | Los proyectos **no tienen fecha de término** ni plazos. Solo estado. No hay alertas de atraso ni gráficos de avance |
| **Registrar debe costar poco** | Agregar una entrada a la bitácora o un componente recién llegado toma menos de un minuto |
| **El catálogo se escribe una vez** | Un componente (por ejemplo, "ESP32-C3 SuperMini") se describe una sola vez; cada compra y cada proyecto lo referencian |
| **Lo calculable no se guarda** | El disponible, lo asignado a proyectos y el costo de un proyecto se calculan a partir de las compras y las listas de materiales |
| **Privado por defecto, publicable a propósito** | Nada sale del sistema sin que el usuario marque qué es publicable. Las fotos pierden sus metadatos (GPS, cámara) al subirlas |
| **Admin primero** | Lo esporádico (categorías, tiendas, ubicaciones, monedas) vive en el admin de Django. Las pantallas a medida son para el día a día: buscar un componente, ver un proyecto, escribir en la bitácora |

## 3. Usuarios

| Usuario | Descripción | Acceso |
|---|---|---|
| **Dueño** | La persona que compra componentes, hace los proyectos y escribe el blog. Experiencia técnica | Todo, incluido el admin |
| **Lector del blog** (futuro) | Lee los artículos fuera del sistema | **Ninguno.** Solo recibe lo que el dueño exporta |

Es un sistema **personal, con dos cuentas: `admin` y `gabo`**, sin tipos de usuario (D-013). El modelo de datos no impide sumar más usuarios después, pero no se diseña para eso (ver §10).

## 4. Glosario

| Término | Significado |
|---|---|
| **Componente** | Una ficha de catálogo: un *tipo* de pieza (ESP32-WROOM-32, resistencia 10 kΩ ¼ W, sensor BME280). No es una unidad física |
| **Existencia** | Cuántas unidades físicas de un componente hay, y dónde |
| **Pedido** | Una compra a una tienda (un número de orden de AliExpress, un carrito de Amazon, una boleta de tienda local). Tiene una o más líneas |
| **Línea de pedido** | Un componente dentro de un pedido: cantidad, precio unitario, enlace al producto |
| **Ubicación** | Lugar físico: estante › caja › compartimento |
| **Proyecto** | Algo que se quiere construir o ya se construyó. Puede ser solo una idea |
| **Objetivo** | Lo que el proyecto busca lograr; se marca cumplido o no |
| **Tarea** | Un trabajo concreto dentro de un proyecto |
| **Lista de materiales (BOM)** | Los componentes que un proyecto necesita, con cantidad |
| **Bitácora** | Entradas con fecha dentro de un proyecto: avances, errores, aciertos, aprendizajes |
| **Adjunto** | Imagen, diagrama, manual, datasheet u otro archivo asociado a un componente, proyecto o entrada de bitácora |

---

## 5. Requisitos

Prioridad: **I** = imprescindible (primera versión usable), **M** = importante (poco después), **D** = deseable (cuando haya tiempo).

### 5.1 Catálogo de componentes (CAT)

| Código | Requisito | Prioridad |
|---|---|---|
| CAT-1 | Ficha de componente: nombre, categoría, fabricante, modelo o número de parte, descripción breve y **explicación larga en Markdown** (qué es, para qué sirve, cómo se conecta, cuidados) | I |
| CAT-2 | **Categorías jerárquicas** editables en el admin (p. ej. Microcontroladores › ESP32; Sensores › Ambientales; Pasivos › Resistencias) | I |
| CAT-3 | **Especificaciones** como pares nombre–valor–unidad (voltaje de operación 3,3 V; flash 4 MB; protocolo I²C) para comparar y buscar | I |
| CAT-4 | **Etiquetas** libres (wifi, bajo-consumo, 5V-tolerante) | M |
| CAT-5 | **Adjuntos** por componente: imágenes, pinout, datasheet, manual, esquemas (ver DOC) | I |
| CAT-6 | **Enlaces** de referencia: datasheet oficial, documentación, repositorio, tutorial | I |
| CAT-7 | Notas personales sobre el componente ("el regulador se calienta con más de 500 mA") que se suman en el tiempo | M |
| CAT-8 | Un componente puede tener **equivalentes** o alternativas (un clon puede reemplazar al original) | D |
| CAT-9 | Desactivar un componente que ya no interesa, sin borrar su historial | I |

### 5.2 Inventario y ubicaciones (INV)

| Código | Requisito | Prioridad |
|---|---|---|
| INV-1 | Saber **cuántas unidades** hay de cada componente | I |
| INV-2 | **Ubicaciones jerárquicas** (estante › caja › compartimento), editables en el admin | I |
| INV-3 | Una existencia indica componente, ubicación, cantidad y estado (nuevo, usado, dañado, para repuesto) | I |
| INV-4 | **Disponible** = existencias − lo asignado a proyectos en curso (calculado, nunca guardado) | I |
| INV-5 | Ajustar cantidades a mano (se perdió, se quemó, se regaló) dejando un **motivo** registrado | M |
| INV-6 | Lista de inventario con búsqueda (nombre, modelo, etiqueta, especificación), filtros (categoría, ubicación, estado, "sin stock") y paginación, según el patrón de listas (metodología §6) | I |
| INV-7 | Cantidad mínima opcional por componente y aviso de "quedan pocos"; alimenta la lista de compras (FAC-6) | M |
| INV-8 | Exportar el inventario a Excel y CSV con los mismos filtros de la pantalla | M |
| INV-9 | Etiqueta imprimible con código QR para cada caja o compartimento, que lleva a su contenido | D |

### 5.3 Compras y orígenes (COM)

| Código | Requisito | Prioridad |
|---|---|---|
| COM-1 | **Tiendas** editables en el admin (AliExpress, Amazon, Mercado Libre, tienda local…), con su sitio web | I |
| COM-2 | **Pedido:** tienda, vendedor (en AliExpress importa más el vendedor que la tienda), número de orden, fecha de compra, fecha de recepción, moneda, costo de envío, impuestos o cargos de aduana, estado (pedido, en camino, recibido, con problema, cancelado) | I |
| COM-3 | **Línea de pedido:** componente, cantidad, precio unitario, **URL del producto**, variante elegida (color, versión, "con pines soldados") y nota | I |
| COM-4 | Al marcar un pedido como **recibido**, sus líneas se suman al inventario en la ubicación que se indique | I |
| COM-5 | Ver en la ficha de un componente **todas sus compras**: dónde, cuándo, a qué precio y el enlace para volver a comprarlo | I |
| COM-6 | Calificar la compra (llegó bien, llegó falso, no funcionó) para recordar a qué vendedor no volver | M |
| COM-7 | Guardar captura o PDF del producto o del comprobante como adjunto, porque las páginas de AliExpress desaparecen | M |
| COM-8 | Costo unitario efectivo: precio + parte proporcional de envío e impuestos (calculado) | D |
| COM-9 | Montos en la moneda original; y el monto en CLP realmente pagado, ingresado a mano (D-003) | M |

> **Fuera de alcance:** leer automáticamente las páginas de AliExpress o Amazon. Cambian seguido, bloquean a los robots y obligarían a una salida a internet con protección SSRF (metodología §8.3). Los datos se ingresan a mano.

### 5.4 Proyectos (PRY)

| Código | Requisito | Prioridad |
|---|---|---|
| PRY-1 | Ficha de proyecto: nombre, resumen de una línea, **descripción en Markdown**, imagen de portada, etiquetas y enlace a su repositorio de código | I |
| PRY-2 | **Estado sin fechas límite:** idea, en planificación, en curso, en pausa, funcionando, abandonado. Solo se registra *cuándo cambió* el estado, nunca un plazo | I |
| PRY-3 | **Objetivos** del proyecto, ordenables, cada uno con su estado (pendiente, cumplido, descartado) y una nota de cómo se logró o por qué se descartó | I |
| PRY-4 | **Tareas** del proyecto, ordenables, con estado (pendiente, en curso, hecha, descartada), opcionalmente ligadas a un objetivo | I |
| PRY-5 | **Lista de materiales:** componente, cantidad, rol en el circuito ("sensor de temperatura", "alimentación") y si está *considerado*, *asignado* (reservado del inventario) o *instalado* (ya no vuelve) | I |
| PRY-6 | Costo estimado del proyecto según los precios de compra (calculado) | M |
| PRY-7 | La ficha se organiza en **pestañas como páginas propias** (metodología §6): Resumen · Objetivos y tareas · Materiales · Bitácora · Archivos | I |
| PRY-8 | Al desmontar o abandonar un proyecto, **devolver** al inventario los componentes asignados | M |
| PRY-9 | Proyectos relacionados ("versión 2 de…", "usa el módulo de…") | D |
| PRY-10 | Duplicar un proyecto como punto de partida de otro | D |

### 5.5 Factibilidad: ¿qué puedo hacer con lo que tengo? (FAC)

| Código | Requisito | Prioridad |
|---|---|---|
| FAC-1 | Para cada proyecto en estado *idea* o *en planificación*, indicar si **se puede armar con el inventario disponible**, y si no, **qué falta** y cuánto | I |
| FAC-2 | Lista de proyectos filtrable por "se puede armar ahora" / "falta poco (1–2 componentes)" / "falta mucho" | M |
| FAC-3 | Desde lo que falta, un enlace a la última compra de ese componente para volver a pedirlo | M |
| FAC-4 | Considerar los equivalentes (CAT-8) al calcular la factibilidad | D |
| FAC-5 | En la ficha de un componente: **en qué proyectos se usó** y en qué ideas se podría usar | I |
| FAC-6 | **Lista de compras** (calculada): lo que falta para los proyectos en idea, planificación o en curso, más los componentes bajo su cantidad mínima (INV-7). Agrupada por componente, con la cantidad total que falta, para qué proyectos y el enlace a la última compra. Exportable a Excel/CSV | I |

### 5.6 Bitácora (BIT)

El corazón del futuro blog.

| Código | Requisito | Prioridad |
|---|---|---|
| BIT-1 | Entradas con fecha y hora, título y **texto en Markdown** | I |
| BIT-2 | **Tipo de entrada:** avance, error, acierto, aprendizaje, decisión, nota. Se muestra con ícono **y texto**, nunca solo color | I |
| BIT-3 | Una entrada puede tener **imágenes y archivos** (foto del montaje, captura del osciloscopio, salida del monitor serie) | I |
| BIT-4 | Una entrada puede citar componentes, tareas u objetivos del proyecto | M |
| BIT-5 | Para los errores: **síntoma, causa y solución** como campos opcionales, para escribir después la sección "lo que salió mal" | M |
| BIT-6 | Bloques de código con resaltado (fragmentos de Arduino, MicroPython, ESPHome) | M |
| BIT-7 | Cada entrada y cada imagen tiene una marca **publicable** (por defecto, no) | I |
| BIT-8 | Vista cronológica de todas las bitácoras, filtrable por tipo ("todos mis errores") | D |
| BIT-9 | Escribir una entrada rápida en pocos pasos: un formulario corto con lo mínimo (tipo, texto, foto) | I |

### 5.7 Documentos, imágenes y diagramas (DOC)

| Código | Requisito | Prioridad |
|---|---|---|
| DOC-1 | Adjuntar archivos a componentes, proyectos, entradas de bitácora y pedidos, con título y tipo (foto, diagrama, esquemático, pinout, datasheet, manual, código, otro) | I |
| DOC-2 | Formatos permitidos: JPG, PNG, WebP, PDF, y como archivo descargable: `.fzz` (Fritzing), `.kicad_*`, `.zip`, `.ino`, `.py`, `.txt`. Tamaño máximo configurable | I |
| DOC-3 | Las imágenes se **reprocesan al subirlas**: se quitan los metadatos EXIF (GPS), se corrige la orientación y se genera una miniatura | I |
| DOC-4 | **Diagramas Mermaid** escritos en el Markdown (flujos, máquinas de estado, conexiones simples), dibujados en el navegador con Mermaid servido desde `static/vendor/` | M |
| DOC-5 | Los adjuntos **se sirven solo con sesión iniciada**, nunca como archivos públicos | I |
| DOC-6 | SVG solo como descarga (`Content-Disposition: attachment`), nunca mostrado en línea, porque puede contener código | I |
| DOC-7 | Galería de imágenes por proyecto y por componente | M |
| DOC-8 | Un mismo datasheet puede servir a varios componentes sin subirlo dos veces | D |

### 5.8 Blog (BLG)

| Código | Requisito | Prioridad |
|---|---|---|
| BLG-1 | **Exportar un proyecto como borrador de artículo** en Markdown con *front matter* (título, fecha, etiquetas, resumen), compatible con generadores de sitios estáticos (Hugo, Jekyll, Astro) | M |
| BLG-2 | El borrador incluye **solo lo marcado como publicable**: descripción, objetivos y su resultado, lista de materiales (sin precios ni enlaces de compra, salvo que se pida), entradas de bitácora agrupadas en avances, errores y aciertos | M |
| BLG-3 | La exportación es un `.zip` con el Markdown y sus imágenes publicables, ya sin metadatos | M |
| BLG-4 | Vista previa del artículo dentro del sistema antes de exportarlo | D |
| BLG-5 | Registrar dónde y cuándo se publicó (URL del artículo) | D |

> **Fuera de alcance:** publicar directamente en el blog o hacer del sistema el blog. El sistema es privado; el blog vive aparte y recibe un archivo.

### 5.9 Búsqueda y navegación (BUS)

| Código | Requisito | Prioridad |
|---|---|---|
| BUS-1 | **Búsqueda global** (componentes, proyectos, bitácora, pedidos) desde el menú | M |
| BUS-2 | Pantalla de inicio: proyectos en curso, últimas entradas de bitácora, pedidos en camino y proyectos que se pueden armar ahora | M |
| BUS-3 | Búsqueda por especificación ("3,3 V", "I²C") | D |

### 5.10 Requisitos transversales

| Código | Requisito | Prioridad |
|---|---|---|
| AUT-1 | Toda pantalla exige sesión (`LoginRequiredMiddleware`); login propio y una sola puerta de entrada | I |
| AUT-2 | Protección contra fuerza bruta con `django-axes` | I |
| SEG-1 | Configuración segura por defecto según metodología §8.1 (CSP estricta, cookies, `DEBUG=False`, clave obligatoria) | I |
| SEG-2 | Contenido Markdown **sanitizado** al convertirlo a HTML (lista blanca de etiquetas, sin HTML crudo ni `javascript:`) | I |
| SEG-3 | Las URL de tiendas y referencias se muestran como enlaces externos solo si son `http`/`https`, con `rel="noopener noreferrer"` | I |
| SEG-4 | Validación de archivos subidos por contenido (no solo por extensión), con tamaño máximo; nombre de archivo generado por el sistema | I |
| SEG-5 | Exportaciones Excel/CSV con celdas neutralizadas (`=`, `+`, `-`, `@`) | M |
| SEG-6 | Auditoría con `django-auditlog` de todos los modelos | I |
| ACC-1 | WCAG 2.2 AA verificado con Playwright + axe-core: 0 violaciones en tema claro, oscuro y celular | I |
| ACC-2 | Todo funciona sin JavaScript; HTMX solo acelera (mejora progresiva) | I |
| ACC-3 | Las imágenes tienen texto alternativo obligatorio al subirlas (sirve también para el blog) | I |
| UI-1 | Interfaz en español de Chile; tema claro, oscuro o automático | I |
| UI-2 | Usable en un celular de 390 px de ancho, sin desplazamiento horizontal | I |
| OPE-1 | Respaldos con `pg_dump` **y de la carpeta de archivos** (`data/media`), con restauración de prueba (metodología §12.2) | I |
| OPE-2 | `/salud/` para monitoreo | I |

---

## 6. Modelo de datos (propuesta)

Todos los modelos heredan de `ModeloBase` (`creado`, `modificado`). Las relaciones con historial usan `PROTECT`; lo normal es desactivar, no borrar.

```mermaid
erDiagram
    Categoria ||--o{ Categoria : "contiene"
    Categoria ||--o{ Componente : "clasifica"
    Componente ||--o{ Especificacion : "tiene"
    Componente }o--o{ Etiqueta : "lleva"
    Componente ||--o{ Existencia : "se guarda en"
    Ubicacion ||--o{ Ubicacion : "contiene"
    Ubicacion ||--o{ Existencia : "guarda"
    Componente ||--o{ AjusteInventario : "registra"
    Tienda ||--o{ Pedido : "vende"
    Pedido ||--|{ LineaPedido : "incluye"
    Componente ||--o{ LineaPedido : "se compra en"
    Proyecto ||--o{ Objetivo : "busca"
    Proyecto ||--o{ Tarea : "requiere"
    Objetivo |o--o{ Tarea : "agrupa"
    Proyecto ||--o{ Material : "necesita"
    Componente ||--o{ Material : "se usa en"
    Proyecto ||--o{ EntradaBitacora : "registra"
    Proyecto ||--o{ CambioEstado : "historial"
    Proyecto }o--o{ Etiqueta : "lleva"
    Adjunto }o--|| Componente : "de"
    Adjunto }o--|| Proyecto : "de"
    Adjunto }o--|| EntradaBitacora : "de"
    Adjunto }o--|| Pedido : "de"
```

| Modelo | Campos principales | Notas |
|---|---|---|
| `Categoria` | nombre, padre, orden | Jerárquica; solo en el admin |
| `Componente` | nombre, categoria, fabricante, modelo, resumen, explicacion (Markdown), notas, enlaces, cantidad_minima, activo | Ficha de catálogo |
| `Especificacion` | componente, nombre, valor, unidad, orden | Pares nombre–valor |
| `Etiqueta` | nombre | Compartida por componentes y proyectos |
| `Ubicacion` | nombre, padre, descripcion | Jerárquica; solo en el admin |
| `Existencia` | componente, ubicacion, cantidad, estado | Una fila por componente + ubicación + estado. Por cantidad, no por unidad (D-001) |
| `AjusteInventario` | componente, ubicacion, diferencia, motivo | INV-5; también las sumas que hace COM-4 |
| `Tienda` | nombre, sitio_web | Solo en el admin |
| `Pedido` | tienda, vendedor, numero_orden, fecha_compra, fecha_recepcion, moneda, envio, impuestos, total_clp, estado, calificacion, nota | `total_clp`: lo realmente pagado, a mano (D-003) |
| `LineaPedido` | pedido, componente, cantidad, precio_unitario, url_producto, variante, nota | |
| `Proyecto` | nombre, slug, resumen, descripcion (Markdown), estado, portada, repositorio, activo | **Sin fecha de término** |
| `CambioEstado` | proyecto, estado_anterior, estado_nuevo | Fecha = `creado` |
| `Objetivo` | proyecto, texto, estado, nota_resultado, orden | |
| `Tarea` | proyecto, objetivo (opcional), titulo, detalle, estado, orden | |
| `Material` | proyecto, componente, cantidad, rol, situacion (considerado, asignado, instalado) | Lista de materiales. Solo *instalado* descuenta del inventario (D-002) |
| `EntradaBitacora` | proyecto, fecha, tipo, titulo, texto (Markdown), sintoma, causa, solucion, publicable | |
| `Adjunto` | archivo, miniatura, titulo, tipo, texto_alternativo, publicable + componente, proyecto, entrada o pedido | D-005: cuatro claves foráneas opcionales y una restricción "exactamente una" |

**Cálculos (no se guardan):** disponible por componente, asignado a proyectos, factibilidad de un proyecto, costo de un proyecto, costo unitario efectivo.

---

## 7. Pantallas

| Pantalla | Tipo | Contenido |
|---|---|---|
| Inicio | A medida | BUS-2 |
| Inventario | A medida (lista HTMX) | INV-6, exportación INV-8 |
| Ficha de componente | A medida, con pestañas | Descripción y especificaciones · Existencias · Compras · Proyectos · Archivos |
| Proyectos | A medida (lista HTMX) | Filtro por estado y factibilidad |
| Ficha de proyecto | A medida, con pestañas | PRY-7 |
| Nueva entrada de bitácora | A medida, formulario corto | BIT-1, BIT-3, BIT-9 |
| Lista de compras | A medida | FAC-6, exportación |
| Pedidos | A medida (lista HTMX) | Filtro por estado y tienda; "recibir pedido" (COM-4) |
| Categorías, ubicaciones, tiendas, etiquetas | Admin de Django | Uso esporádico |
| Auditoría | Admin, solo lectura | SEG-6 |

Menú: **Inicio · Inventario · Proyectos · Pedidos · Admin**.

Apps de Django (una por sección del menú, metodología §3): `core`, `inventario` (categorías, componentes, especificaciones, ubicaciones, existencias), `compras` (tiendas, pedidos, líneas), `proyectos` (proyectos, objetivos, tareas, materiales, bitácora) y `archivos` (adjuntos, compartidos por todas).

---

## 8. Seguridad y privacidad

Además de lo que exige la metodología (§8):

| Riesgo | Mitigación |
|---|---|
| Fotos del taller publicadas con la **ubicación GPS de la casa** | DOC-3: EXIF eliminado al subir, no al exportar. El original con metadatos no se guarda |
| XSS desde Markdown, nombres o URL copiadas de tiendas | SEG-2 (Markdown sanitizado con lista blanca), autoescape de Django, SEG-3 |
| Archivos maliciosos (SVG con script, PDF, ZIP) | SEG-4 y DOC-6: validación por contenido, nombre generado, SVG solo como descarga, `X-Content-Type-Options: nosniff`, CSP |
| Acceso a manuales y fotos sin sesión | DOC-5: los archivos no van en `/media/` público; los entrega una vista con sesión |
| Bomba de descompresión en imágenes | Límite de píxeles de Pillow (`MAX_IMAGE_PIXELS`) y tamaño máximo de archivo |
| Filtrar precios, vendedores o enlaces de compra al blog | BLG-2: la exportación solo toma lo publicable y omite precios y enlaces por defecto |
| Pérdida de datos | OPE-1: respaldo de la base **y** de los archivos, que sin la base pierden su contexto. Al correr en un solo equipo (D-012), el respaldo va a **otro disco** (externo o NAS), no al mismo |
| Contraseña y sesión sin cifrar por el WiFi de la casa (D-012) | Riesgo aceptado en `DECISIONES.md`: WiFi cifrado, bloqueo por fuerza bruta, sesión de 30 días (D-079). La base de datos no se ve desde la red |

**Datos personales:** el sistema casi no guarda datos personales de terceros (como mucho, nombres de vendedores). No requiere plazos de retención en la primera versión.

---

## 9. Métricas de éxito

Al ser una herramienta personal, el éxito es de uso:

- Registrar un componente recién llegado (pedido → recibido → ubicado) en **menos de 2 minutos**.
- Escribir una entrada de bitácora en **menos de 1 minuto**.
- Saber **qué comprar** para un proyecto con un solo clic.
- Responder "¿tengo un sensor de humedad?" y "¿dónde está?" en **menos de 10 segundos**.
- Exportar un proyecto a un borrador de artículo que necesite **solo edición**, no reescritura.

---

## 10. Fuera de alcance

- Fechas de término, plazos, diagramas de Gantt o recordatorios de proyectos.
- Varios usuarios, permisos por usuario o compartir proyectos (D-013).
- Leer datos automáticamente desde AliExpress, Amazon u otras tiendas; seguimiento de envíos.
- Ser el blog o publicar en él directamente.
- Editor de esquemáticos dentro del sistema (los diagramas se hacen en Fritzing, KiCad, draw.io o Mermaid y se adjuntan).
- Acceso desde fuera de la casa (internet). Si cambia, se reevalúa D-012: HTTPS, proxy y respaldo fuera de la casa.
- Aplicación móvil nativa.
- Contenedor `worker` en la primera versión: con un solo usuario, las miniaturas y exportaciones son rápidas y pueden hacerse en la misma petición. Se agrega si medir demuestra que hace falta.

---

## 11. Decisiones tomadas

El usuario aceptó todas las recomendaciones el 2026-12-05. El detalle, con motivo y consecuencias, está en [`DECISIONES.md`](DECISIONES.md).

| N° | Decisión |
|---|---|
| D-001 | Inventario **por cantidad**, no por unidad individual |
| D-003 | Montos en la **moneda original** y el **CLP pagado**, ingresado a mano |
| D-004 | Diagramas como adjuntos; **Mermaid** en una iteración posterior |
| D-005 | `Adjunto` con **cuatro claves foráneas** opcionales y restricción "exactamente una" |
| D-006 | Modelo `Etiqueta` **propio**, sin `django-taggit` |
| D-008 | El proyecto se llama **Bodega** |
| D-009 | **Lista de compras** como requisito imprescindible (FAC-6) |
| D-010 | Sin contenedor `worker` en la primera versión |
| D-012 | Se ve desde la **red de la casa** en `http://<IP>:8001/`, sin HTTPS. Reemplaza a D-007 |
| D-013 | **Dos usuarios**, `admin` y `gabo`, sin tipos de usuario. Reemplaza a D-011 |
| D-015 | **Disponible** = existencias nuevas + usadas |
| D-016 | Componentes en un **formulario propio**, no en el admin. Reemplaza a D-014 |
| D-017 | Adjuntos de hasta **50 MB**; imágenes y PDF se muestran; SVG, Fritzing, KiCad, ZIP y código, solo como descarga |
| D-018 | Fotos desde el celular: cámara o galería, a elección |
| D-019 | Lista **"por comprar"** manual, adelantada a la iteración 3; la lista calculada (FAC-6) la incluirá |
| D-020 | Pedidos en CLP o USD, con el total pagado en CLP; tiendas iniciales AliExpress, Amazon y Mercado Libre |
| D-021 | Solo "Recibir pedido" deja un pedido recibido y suma al inventario, línea por línea |
| D-022 | Asignado reserva, instalado descuenta (con ajuste); un proyecto abandonado no reserva. Reemplaza a D-002 |
| D-023 | La portada de un proyecto es una de sus fotos adjuntas |
| D-024 | Lista de compras exportable en CSV para Excel, a salvo de inyección de fórmulas |
| D-025 | Etiquetas en `core`, compartidas |
| D-026 | Lista de compras: el mayor entre lo calculado y lo anotado |
| D-027 | Descargar la base en SQLite: solo datos, sin credenciales ni adjuntos |
| D-028 | Bitácora solo de proyectos, con una página de todas las bitácoras; código sin colores hasta el blog |
| D-029 | La iteración 6 se parte: blog (6) y encontrar (7); el inventario se exporta en CSV |
| D-030 | Artículo en `.zip`: Markdown y HTML genéricos, con las imágenes al lado |
| D-033 | Búsqueda sin tildes, con adjuntos y especificaciones; CSV del inventario por componente |
| D-034 | Código coloreado con Pygments en el servidor, con un estilo por tema |
| D-035 | Menú plegable en el celular, con `<details>`, sin JavaScript |
| D-036 | Sin respaldos automáticos, sin desmontar proyectos y sin calificar compras |
| D-037 | Ajustes a mano desde la ficha, con un motivo de una lista fija y una nota |
| D-038 | Etiquetas en los componentes, las mismas de los proyectos |
| D-039 | Costo de un proyecto con la última compra, todo incluido, por semestre y sin inflación |
| D-040 | Citas en la bitácora con casillas, con enlaces de ida y vuelta |
| D-041 | Diagramas Mermaid dibujados en un marco aparte, el único con estilos en línea |
| D-042 | Sin etiquetas con código QR |
| D-043 | Galería: pestaña en el proyecto, con la bitácora; en el componente, con las entradas que lo citan |
| D-044 | Equivalentes por pares, en ambos sentidos y sin cadenas; cuentan en la factibilidad, con aviso |
| D-045 | Duplicar un proyecto sin bitácora ni archivos, y proyectos relacionados con nota libre |
| D-046 | Un componente usa el documento de otro, sin copiarlo; solo su dueño lo quita, y de todos |
| D-047 | Una URL del artículo publicado y su fecha, en la pestaña Artículo |
| D-048 | Sin sugerencias de uso (FAC-5) ni diagramas con la paleta de Bodega |
| D-049 | Arrastrar y soltar el archivo en la página de subida; el título toma el nombre del archivo |
| D-050 | Buscar al escribir en categoría, ubicación y componente, sin tildes |
| D-051 | Clonar un componente: el formulario nuevo con su ficha copiada, sin cantidades |
| D-052 | Menú más corto, búsqueda en la cabecera, Config con el tema y el admin, pestañas en Inventario |
| D-054 | Categorías, ubicaciones y tiendas en Config; solo se quita lo vacío |
| D-055 | Ordenar arrastrando (SortableJS), con «subir» y «bajar» |
| D-056 | Crear categorías y ubicaciones al vuelo, en una ventana con HTMX |
| D-057 | Foto representativa del componente, con su miniatura en el inventario |
| D-058 | Lo que se sube llega marcado como publicable |
| D-059 | Archivos Markdown (`.md`) como adjuntos, para descargar |
| D-060 | Fotos y documentos en las ubicaciones |
| D-061 | Los `.md` se ven formateados |
| D-062 | La portada de cada proyecto en la lista y en su resumen; sin elegir, la primera foto |
| D-063 | Pestaña «Ubicaciones» en el inventario, como la lista de componentes |
| D-064 | El texto alternativo se completa con el título al subir; al editar se sigue exigiendo |
| D-065 | En la ficha, fotos de sus ubicaciones y de otros componentes (también como representativa); editar una ubicación vuelve a donde vino |
| D-066 | Las imágenes se abren en un visor sobre la página, con «Abrir más grande en una ventana nueva» |
| D-067 | La estrella marca la foto principal de un componente, un proyecto o una ubicación |
| D-068 | Ayuda en Markdown, mapa del sitio y la ayuda en el buscador; pie con ambos en todas las páginas |
| D-069 | Agentes de IA por una API con tokens revocables (solo su huella) e historial de cada acción; nunca eliminar |
| D-070 | Las ubicaciones llevan al inventario filtrado por ellas; ahí, «3 de 10» y «Agregar componente» con la ubicación elegida; especificaciones en cada fila; «Editar» como botón; la estrella también en el visor |
| D-071 | Ubicaciones cuentan con lo de adentro («10 componentes / 200 en total»); columna «Acciones» con «Editar» al final de toda lista con edición |
| D-072 | Guardar y paginador a la derecha; paginador también arriba; soltar algo que no es un archivo avisa |
| D-073 | Ficha del componente por pregunta; acciones de archivo con ícono; la búsqueda llega a todo, agrupada por tipo |
| D-074 | Etiquetas navegables: su página, renombrar, fusionar y quitar; los chips llevan a ella |
| D-075 | Selector de etiquetas buscable con «crear al vuelo»; editar las etiquetas desde la ficha |
| D-076 | Editor de Markdown común con barra y vista previa; la ayuda sigue en archivos, con notas del usuario |
| D-077 | Cookies con nombre propio: otro Django en el mismo equipo cerraba la sesión |
| D-078 | «Mis notas» en cada tema de la ayuda y temas propios |
| D-079 | Sesión de 30 días |
| D-080 | Fechas con un solo formato: larga en fichas, corta en listas |
| D-081 | El taller en números en el inicio |
| D-082 | «Ajustar» desde la lista del inventario |
| D-083 | Ubicaciones en un solo lugar: el inventario; Config solo ordena |
| D-084 | Estilo Material con la forma en relieve, claro y oscuro, sin selector (reemplaza a D-053 y a las paletas de D-034) |
| D-085 | «Por comprar» del inicio cuenta la lista de compras |
| D-086 | El inicio muestra lo que hay: sus proyectos, sin tarjetas vacías y la bitácora a un paso |
| D-087 | Endurecimiento del historial de agentes y de las subidas |

---

## 12. Propuesta de iteraciones

| Iteración | Contenido | Requisitos |
|---|---|---|
| **0** ✔ | Esqueleto según la metodología: Docker, settings seguros, login, menú, `/salud/`, errores, front-end en `static/vendor/`, tests de reglas, documentación base | AUT, SEG-1, SEG-6, UI, OPE-2 |
| **1** ✔ | Catálogo e inventario: categorías, componentes, especificaciones, ubicaciones, existencias; lista y ficha. Adelantó SEG-2 y SEG-3 | CAT-1…3, CAT-6, CAT-7, CAT-9, INV-1…4, INV-6, SEG-2, SEG-3 |
| **2** ✔ | Formulario propio de componentes (D-016); adjuntos seguros e imágenes sin EXIF | DOC-1…3, DOC-5, DOC-6, SEG-4, ACC-3, CAT-5 |
| **3** ✔ | Compras: tiendas, pedidos, líneas, recibir pedido; lista "por comprar" (D-019); adjuntos en pedidos | COM-1…5, COM-7, COM-9 |
| **4** ✔ | Proyectos: ficha con pestañas, objetivos, tareas, lista de materiales, factibilidad y **lista de compras**; además, descargar la base en SQLite (D-027) | PRY-1…5, PRY-7, FAC-1, FAC-3, FAC-5, FAC-6, INV-4, INV-7 |
| **5** ✔ | Bitácora con entrada rápida y una página de todas las bitácoras (D-028) | BIT-1…3, BIT-5, BIT-7…9 |
| **6** ✔ | Exportación al blog con vista previa y resaltado de código (D-029, D-030, D-034) | BLG-1…4, BIT-6 |
| **7** ✔ | Temas claro y oscuro con paletas del usuario (D-034); encontrar: búsqueda global sin tildes, inicio, menú plegable en el celular y exportación del inventario en CSV (D-029, D-033, D-035) | UI-2, BUS-1…3, INV-8, SEG-5 |
| **8** ✔ | Mantener el inventario al día y completar: ajustes a mano (D-037), filtro de factibilidad, etiquetas en componentes, costo de un proyecto, citas en la bitácora y diagramas Mermaid. Sin respaldos automáticos, desmontar ni calificar compras (D-036) | INV-5, FAC-2, CAT-4, PRY-6, BIT-4, DOC-4 |
| **9** ✔ | Ver y reutilizar: galería, equivalentes en la factibilidad, duplicar y relacionar proyectos, costo unitario efectivo a la vista. Sin QR (D-042) | DOC-7, CAT-8, FAC-4, PRY-9, PRY-10, COM-8 |
| **10** ✔ | Terminar lo pendiente: un documento para varios componentes, arrastrar y soltar archivos (D-049), buscar al escribir (D-050), clonar componentes (D-051) y registrar la publicación. Sin sugerencias de uso ni diagramas con la paleta de Bodega (D-048) | DOC-8, BLG-5 |
| **11** ✔ | Ordenar la casa: navegación, naranjo en el oscuro, categorías, ubicaciones y tiendas en Config, ordenar arrastrando, crear al vuelo y foto representativa (D-052 a D-057); además, «publicable» al subir (D-058) y archivos Markdown (D-059) | DOC-2 (`.md`) |
| **12** ✔ | Dónde están las cosas y ayuda: fotos en las ubicaciones (D-060), los `.md` formateados (D-061), portadas (D-062), pestaña Ubicaciones (D-063), texto alternativo desde el título (D-064), fotos ajenas en la ficha y volver a donde se venía (D-065), visor (D-066), la estrella (D-067), ayuda y mapa del sitio (D-068) | DOC-2 |
| **13** ✔ | Conectar un agente de IA: API con tokens, historial de sus acciones y servidor MCP; lectura y crear y editar sin eliminar (D-069); además, ubicaciones que llevan a lo que hay (D-070) y coherencia de las listas (D-071) | — |
| **14** ✔ | Etiquetas navegables: su página, renombrar, fusionar y quitar (D-074), selector buscable y edición desde la ficha (D-075); además, guardar y paginador a la derecha (D-072), ficha por pregunta, acciones con ícono y búsqueda en todo (D-073) | CAT-4 |
| **15** ✔ | Editar la ayuda: notas propias en cada tema y temas propios (D-078), con un editor de Markdown común a todo Bodega (D-076); además, cookies con nombre propio (D-077) y sesión de 30 días (D-079) | — |
| **16** ✔ | Coherencia de la revisión de la iteración 13: fechas con un solo formato (D-080), números en el inicio (D-081), ajustar desde la lista (D-082) y ubicaciones en un solo lugar (D-083) | — |
| **17** ✔ | El inicio con el uso real: la lista de compras en los números (D-085), los proyectos y la bitácora a un paso, sin tarjetas vacías (D-086) | — |
| **18** ✔ | Seguridad: hallazgos de la revisión de la API y las subidas (D-087) | — |

Cada iteración cierra con sus tests en verde, `ruff` limpio y la revisión en navegador sin violaciones (metodología §10). ✔ = cerrada; el detalle está en [HISTORIAL.md](HISTORIAL.md).

---

## 13. Estado de los requisitos

Al 2026-12-07, tras la iteración 16. Los que no aparecen están **pendientes**; los **descartados** quedan fuera por decisión del usuario.

| Código | Estado | Iteración | Nota |
|---|---|---|---|
| AUT-1 | Hecho | 0 | |
| AUT-2 | Hecho | 0 | |
| SEG-1 | Hecho | 0 | Sin HTTPS por D-012 (riesgo aceptado) |
| SEG-2 | Hecho | 1, 6 | `core/textos.py` con `nh3`; desde la iteración 6, solo las clases de Pygments |
| SEG-3 | Hecho | 1 | `CampoURL`; enlaces externos con `rel="noopener noreferrer"` |
| SEG-4 | Hecho | 2 | `archivos/revision.py`; además, corte por tamaño mientras el archivo llega |
| SEG-6 | Hecho | 0–5 | Usuarios, grupos, inventario, adjuntos, compras, proyectos y bitácora |
| ACC-1 | Hecho | 0–7 | Se revisa en cada iteración |
| ACC-2 | Hecho | 0–7 | Se revisa en cada iteración |
| ACC-3 | Hecho | 2, 5 | Al subir y al editar; también en la foto de la entrada rápida |
| UI-1 | Hecho | 0 | |
| UI-2 | Hecho | 0–7 | Desde la iteración 7, el menú se pliega en el celular (D-035) |
| OPE-1 | Parcial | 0 | Documentado y probado en `OPERACION.md`; sin automatizar, por decisión (D-036) |
| OPE-2 | Hecho | 0 | |
| CAT-1 | Hecho | 1 | Formulario propio desde la iteración 2 (D-016) |
| CAT-2 | Hecho | 1 | Con 85 categorías iniciales |
| CAT-3 | Hecho | 1 | |
| CAT-4 | Hecho | 8, 14 | Las mismas etiquetas de los proyectos (D-038): ficha, lista, filtro, CSV y búsqueda global; desde la 14, su página, renombrar y fusionar, selector buscable (D-074, D-075) |
| CAT-8 | Hecho | 9 | Pares en ambos sentidos y sin cadenas, con nota, desde su propia página (D-044) |
| CAT-5 | Hecho | 2 | Sección "Fotos y documentos" en la ficha |
| CAT-6 | Hecho | 1 | |
| CAT-7 | Hecho | 1 | Un campo de notas en Markdown |
| CAT-9 | Hecho | 1 | |
| INV-1 | Hecho | 1 | |
| INV-2 | Hecho | 1 | Sin ubicaciones de partida: las crea el usuario |
| INV-3 | Hecho | 1 | |
| INV-4 | Hecho | 1, 4 | Disponible = nuevas + usadas − asignado en proyectos no abandonados (D-015, D-022) |
| INV-5 | Hecho | 4, 8 | Desde la ficha, con un motivo de una lista fija y una nota (D-037); también al instalar un material |
| INV-7 | Hecho | 4 | Aviso "Quedan pocos" y filtro "Bajo su mínimo" |
| INV-6 | Hecho | 1 | La búsqueda por especificación (BUS-3) llegó en la iteración 7, en la búsqueda global |
| FAC-5 | Hecho | 1, 4 | "En proyectos" en la ficha; sin sugerencias de "en qué ideas se podría usar" (D-048) |
| FAC-1 | Hecho | 4 | En la pestaña Materiales, con lo que falta y cuánto |
| FAC-2 | Hecho | 8 | Filtro «Con lo disponible» en la lista de proyectos, combinable con el estado; cada fila dice cuánto falta |
| FAC-4 | Hecho | 9 | Un equivalente disponible cuenta, con aviso en Materiales; reservar e instalar siguen usando el componente del material (D-044) |
| FAC-3 | Hecho | 4 | Enlace de la última compra en lo que falta y en la lista de compras |
| DOC-1 | Hecho | 2–5 | En componentes, pedidos, proyectos y entradas de bitácora |
| PRY-1 | Hecho | 4 | Etiquetas separadas por comas; portada entre las fotos del proyecto (D-023) |
| PRY-2 | Hecho | 4 | Historial de estados con su fecha, también desde el admin |
| PRY-3 | Hecho | 4 | Orden opcional: sin número, al final |
| PRY-4 | Hecho | 4 | |
| PRY-5 | Hecho | 4 | Asignar reserva, instalar descuenta con un ajuste (D-022). Instalar saca de una sola ubicación |
| PRY-6 | Hecho | 8 | Última compra con todo incluido, por semestre, sin ajustar por inflación (D-039) |
| PRY-7 | Hecho | 4, 5 | Resumen · Objetivos y tareas · Materiales · Bitácora · Archivos |
| PRY-9 | Hecho | 9 | Lista simple con nota libre, visible en ambos proyectos (D-045) |
| PRY-10 | Hecho | 9 | Sin bitácora, archivos ni portada; los materiales como considerados; queda relacionado con el original (D-045) |
| BIT-1 | Hecho | 5 | Fecha y hora editables; título opcional (si falta, la primera línea del texto) |
| BIT-2 | Hecho | 5 | Ícono y texto por tipo |
| BIT-3 | Hecho | 5 | Fotos y archivos en la página de la entrada |
| BIT-4 | Hecho | 8 | Con casillas en la entrada completa; lo citado muestra las entradas que lo citan (D-040) |
| BIT-5 | Hecho | 5 | Solo en las entradas de tipo «Error» |
| BIT-7 | Hecho | 5 | En la entrada y en cada adjunto |
| BIT-8 | Hecho | 5 | `/bitacora/`, con búsqueda y filtros por tipo, proyecto y publicable (D-028) |
| BIT-6 | Hecho | 6 | Pygments en el servidor, con lenguaje indicado; un estilo propio por tema, claro y oscuro (contraste AA, D-034) |
| BLG-1 | Hecho | 6 | `.zip` con Markdown (*front matter* genérico) y HTML genérico (D-030) |
| BLG-2 | Hecho | 6 | Solo lo publicable; nunca precios, tiendas ni enlaces de compra (todavía no se puede pedir incluirlos) |
| BLG-3 | Hecho | 6 | Fotos publicables en `imagenes/`, ya sin metadatos (D-017) |
| BLG-4 | Hecho | 6 | Pestaña Artículo, con lo que queda fuera |
| BLG-5 | Hecho | 10 | Una URL y su fecha en la pestaña Artículo, también en el Resumen; Bodega no publica (D-047) |
| BIT-9 | Hecho | 5 | Tipo, texto y foto en la pestaña; la entrada y la foto se guardan juntas o ninguna |
| COM-1 | Hecho | 3 | En el admin; AliExpress, Amazon y Mercado Libre iniciales |
| COM-2 | Hecho | 3 | Sin calificación (COM-6) |
| COM-3 | Hecho | 3 | |
| COM-4 | Hecho | 3 | Por línea: cuántas llegaron y dónde (D-021) |
| COM-5 | Hecho | 3 | Sección "Compras" en la ficha |
| COM-7 | Hecho | 3 | Adjuntos en el pedido; tipos "comprobante" y "captura del producto" |
| COM-9 | Hecho | 3 | CLP y USD (D-020) |
| FAC-6 | Hecho | 3, 4 | Lista anotada (D-019) y calculada (D-026), con CSV para Excel (D-024) |
| DOC-2 | Hecho | 2, 11, 12 | Más `.svg`, `.kicad_*` y, desde la iteración 11, `.md` (D-059), que desde la 12 se lee formateado (D-061); 50 MB (`ADJUNTOS_TAMANO_MAXIMO`, D-017) |
| DOC-3 | Hecho | 2 | Además, máximo 4096 px |
| DOC-4 | Hecho | 8 | En un marco aparte con su propia CSP; sin JavaScript se ve el código (D-041) |
| DOC-7 | Hecho | 9 | Pestaña Galería en el proyecto, con las fotos de la bitácora; en el componente, las de las entradas que lo citan (D-043) |
| DOC-8 | Hecho | 10 | Un componente usa el documento de otro, sin copiarlo; solo su dueño lo edita o lo quita, y de todos (D-046) |
| DOC-5 | Hecho | 2 | |
| DOC-6 | Hecho | 2 | También el código y los archivos de Fritzing y KiCad |
| BUS-1 | Hecho | 7, 12 | `/buscar/`, sin tildes (D-033): componentes, proyectos, bitácora, pedidos, títulos de archivos y, desde la 12, la ayuda (D-068) |
| BUS-2 | Hecho | 7, 16, 17 | Además, lo que está bajo su mínimo y los números del taller; muestra todos los proyectos salvo los abandonados, los en curso primero (D-086); los pedidos por recibir incluyen los «con problema» |
| BUS-3 | Hecho | 7 | En la búsqueda global: «3,3 V», «3,3v» o el nombre de la especificación |
| INV-8 | Hecho | 7 | Solo CSV para Excel (D-029), una fila por componente (D-033) |
| SEG-5 | Hecho | 4, 7 | `core/csv_excel.py`, en la lista de compras y el inventario |
| PRY-8 | Descartado | 8 | Los proyectos no se desmontan (D-036) |
| COM-6 | Descartado | 8 | D-036 |
| INV-9 | Descartado | 9 | D-042 |
| COM-8 | Hecho | 8, 9 | «Todo incluido» bajo el precio de cada línea del pedido y de cada compra en la ficha, si difiere; también lo usa el costo de un proyecto (D-039) |
