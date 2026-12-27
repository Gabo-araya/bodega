# Arquitectura

Cómo está construido Bodega **hoy**. Lo que viene está en el [PRD](PRD-bodega.md); la historia, en las [iteraciones](HISTORIAL.md).

## Servicios

```mermaid
flowchart LR
    N["Notebook u otro equipo<br/>de la red de la casa"] -->|"http://192.168.1.4:8001"| W
    L["Navegador en el M720q"] -->|"http://127.0.0.1:8001"| W
    subgraph M720q["M720q · Docker Compose (proyecto bodega)"]
        W["web<br/>Django + Gunicorn<br/>puerto 8000"] -->|"red interna<br/>172.31.0.0/24"| D[("db<br/>PostgreSQL 17")]
    end
    V["venv local<br/>tests y runserver"] -->|"127.0.0.1:5433"| D
    C["Claude Code + mcp_bodega<br/>(fuera del contenedor)"] -->|"/api/v1/ con token"| W
    D --- P["data/postgres"]
    W --- MD["data/media"]
```

| Servicio | Imagen | Puerto publicado | Datos | Notas |
|---|---|---|---|---|
| `db` | `postgres:17-trixie` | `127.0.0.1:5433` (solo este equipo) | `data/postgres` | `healthcheck` con `pg_isready` |
| `web` | `bodega-web:local` (del `Dockerfile`) | `0.0.0.0:8001` (red de la casa, D-012) | `data/media` | Gunicorn con 3 workers; estáticos con WhiteNoise; `HEALTHCHECK` contra `/salud/` |

No hay contenedor `worker` (D-010). El servidor MCP (`mcp_bodega/`, D-069) no es un servicio: Claude Code lo lanza por stdio cuando lo usa, en su propio entorno (`mcp_bodega/.venv`), y solo habla con la API; no entra a la imagen (`.dockerignore`). Los puertos 8001 y 5433, y la subred `172.31.0.0/24`, evitan chocar con otro proyecto del equipo (`vigia`). Todo es configurable en `.env`.

**Endurecimiento del contenedor `web`:** usuario sin privilegios con el UID/GID del equipo, sistema de archivos de solo lectura (`read_only`, con `tmpfs` en `/tmp`), `cap_drop: [ALL]` y `no-new-privileges`.

## Apps de Django

| App | Contenido |
|---|---|
| `core` | Configuración, rutas base, menú, login, `/salud/`, `ModeloBase`, `CampoURL`, `Etiqueta` (compartida, D-025), formularios comunes, formularios con filas (`filas.py`), formatos chilenos (`formatos/es/formats.py`: separador de miles `.`, porque Django no trae `es_CL`). `pares.py`: pares simétricos con nota (`Pares`, la página `core/pares.html` con `editar()` y `quitar()`), que usan los equivalentes y los proyectos relacionados. `catalogos.py`: editar y quitar (solo lo vacío, con el `Collector`) categorías, ubicaciones y tiendas; sus rutas en `urls_config.py` (D-054), menos las de una ubicación, que están en `inventario/urls.py` (R2, D-083: en Config solo se ordena su árbol; las direcciones viejas redirigen). `fechas.py` y el templatetag `fechas`: el formato único de las fechas (D-080) |
| `inventario` | Categorías, ubicaciones, componentes, especificaciones, enlaces, existencias y equivalentes. Los componentes se cargan en un formulario propio (D-016); categorías y ubicaciones, en el admin. `equivalentes.py` (CAT-8, D-044): los pares de `Equivalencia` con `core/pares.py`, en su propia página (`/inventario/<pk>/equivalentes/`). `documentos.py` (DOC-8, D-046): los documentos de otros componentes que uno usa (`Componente.documentos_compartidos`, muchos a muchos con `Adjunto`), sin copiar el archivo; el adjunto sigue teniendo un solo dueño (D-005). Foto representativa (D-057): `Componente.foto` o, sin elegir, la primera de sus fotos; `Componente.objects.con_foto()` la agrega como `foto_lista_id` (lista y ficha). `config.py`: los árboles de categorías y ubicaciones (`RUTA` dice dónde están las rutas de cada uno; `SOLO_ORDENAR`, qué árbol de Config solo se ordena, D-083) |
| `archivos` | Adjuntos (D-005, D-017): `revision.py` revisa cada archivo por su contenido (Python puro, con Pillow), `servicios.crear_adjunto` es el único camino para guardar uno y `views.py` los entrega solo con sesión. `formularios.RevisaArchivo` revisa el campo `archivo` de cualquier formulario (la subida normal y la entrada rápida de bitácora) y explica si se cortó por tamaño. `subidas.LimiteDeTamano` corta un archivo excesivo mientras llega. El admin no sube archivos. **Para dar adjuntos a un dueño nuevo:** su clave foránea en `Adjunto`, su nombre en `archivos.models.DUENOS` (componente, pedido, proyecto, entrada y, desde D-060, ubicación; de ahí salen la restricción y `Adjunto.dueno`) y en `archivos.views.CON_DUENO`, `migas()` en el modelo dueño (y `url_adjuntos()` si sus adjuntos viven en otra página que su ficha, como la pestaña Archivos de un proyecto), una ruta que llame a `archivos.views.subir(request, proyecto=…)` y la parcial `archivos/parciales/adjuntos.html` en su ficha con `contexto_adjuntos()` |

| `compras` | Tiendas, pedidos con sus líneas y la lista "por comprar" (D-019…D-021). Las tiendas se editan en el admin; el estado "recibido" solo lo pone `servicios.recibir()`: en una transacción y con el pedido bloqueado (`select_for_update`), suma a las existencias "nuevo" y anota lo recibido en cada línea, así que una segunda recepción no suma nada. `costos.py` (COM-8): el costo unitario efectivo de una línea, en pesos y con su parte del envío y los impuestos (`precio_efectivo`, `con_subtotal_del_pedido`), que muestran el pedido y la ficha del componente (filtro `costo_efectivo`) y usa el costo de un proyecto |

| `proyectos` | Proyectos sin fechas límite, su historial de estados, objetivos, tareas y materiales (D-022, D-023). `servicios.instalar()` descuenta en una transacción con el material y la existencia bloqueados (`select_for_update`), así que un segundo envío no descuenta de nuevo; `servicios.factibilidad()` dice qué falta (FAC-1) con el enlace de la última compra (FAC-3, `servicios.ultimas_compras()`, una consulta con `DISTINCT ON`); `factibilidad()`, `cuanto_falta()` y `armables()` cubren lo que falta con lo que sobra de los equivalentes directos (FAC-4, D-044, `servicios._cubrir()`: nada se cuenta dos veces en un proyecto); `servicios.lista_de_compras()` arma la lista calculada (D-026). `servicios.duplicar()` copia un proyecto en una transacción y `servicios.relacionados` son los pares de `Relacion` (PRY-9, PRY-10, D-045). `inventario.formularios.elegir_componente()` prepara el selector de componentes de pedidos y materiales. `proyectos` depende de `inventario`; la única referencia al revés es un import local en `con_cantidades()` y la clave foránea por nombre de `AjusteInventario.material` |
| `agentes` | Agentes de IA (D-069): `TokenAgente` (solo la huella SHA-256; se revoca, no se borra) y `AccionAgente` (el historial, que no se edita ni se borra). `config.py`: tokens e historial en Config, solo staff. `api.py`: el decorador `herramienta` (token Bearer, método, permiso, límites por minuto, autor en la auditoría con `set_actor`, historial y JSON sin caché), `cuerpo` y `validar` (el formulario de la página como validación). `lectura.py` y `escritura.py`: las herramientas, que reutilizan filtros, servicios y formularios de las demás apps; `urls.py`: `/api/v1/`. **Para agregar una herramienta:** una función con `@herramienta`, su ruta y su función en `mcp_bodega/servidor.py` (un test lo exige) |

### `core`

| Archivo | Responsabilidad |
|---|---|
| `settings.py` | Toda la configuración. Los secretos salen de `.env`; si falta algo, gana la opción segura |
| `urls.py` | `/`, `/entrar/`, `/salir/`, `/salud/`, `/admin/` y las rutas provisionales del menú |
| `menu.py` | Única definición del menú: una `dataclass` `Seccion` por sección. Una sección con `iteracion` es provisional y muestra en qué iteración llega (desde la iteración 4 no queda ninguna; el mecanismo sigue para las que vengan). Desde la iteración 11 (D-052): Inventario (también marcada en «Por comprar» y Pedidos, por sus `prefijos`), Proyectos, Bitácora y Config. La búsqueda, «+ Nuevo» y Salir van en la cabecera (`base.html`) |
| `context_processors.py` | Entrega el menú a `base.html`, con la sección actual marcada |
| `views.py` | Inicio, sección provisional, `/salud/` y la redirección del login del admin |
| `models.py` | `ModeloBase` abstracto (`creado`, `modificado`), `CampoURL` (solo `http`/`https`; completa `https://`) y `Etiqueta` (única sin distinguir mayúsculas) |
| `formularios.py` | `EstiloBootstrap`: clase de Bootstrap por control y errores ligados al campo (`is-invalid`, `aria-describedby`); con `marcar_errores = False` (filtros) un valor inválido se ignora. `FormularioEntrar` para el login. `ConEtiquetas` (D-038): etiquetas separadas por comas en el formulario de un proyecto o un componente, con `separar_etiquetas` |
| `htmx.py` | `render_htmx`: página completa o fragmento según `HX-Request`, con `Vary: HX-Request`; la restauración del historial recibe la página completa |
| `textos.py` y `templatetags/textos.py` | `markdown_a_html` y el filtro `markdown_seguro`: Markdown convertido y sanitizado con `nh3` (SEG-2). Los títulos se corren para que el más alto del texto quede en `<h3>` (sin saltos de nivel, escriba el usuario `#` o `###`), o en el nivel que se pida (`markdown_seguro:4` bajo un `<h3>` propio, `:2` bajo el `<h1>` de una entrada). Los bloques de código con lenguaje se colorean con Pygments (BIT-6, D-034; `EstiloClaro` y `EstiloOscuro`, con la paleta de cada tema) y nh3 solo deja pasar las clases de Pygments (`allowed_classes`); `css_del_codigo()` genera `static/css/codigo.css` (un test revisa que esté al día y que los colores cumplan AA); sin `id`, sin imágenes, enlaces solo http, https o mailto |
| `exportar_sqlite.py` | D-027: crea las tablas de `core`, `inventario`, `archivos`, `compras` y `proyectos` con el editor de esquemas de SQLite, en una conexión suelta (un `DatabaseWrapper` propio, sin tocar `django.db.connections`) y en un directorio temporal que se borra siempre. Copia valor por valor (sin `save()` ni `bulk_create()`, que reescribirían `creado` y `modificado`) desde una foto `REPEATABLE READ READ ONLY` de PostgreSQL. Agrega la tabla `bodega_exportacion` (fecha y contenido) y, antes de entregar, revisa que no haya tablas `auth_`, `django_`, `axes_` ni `auditlog_` |
| `csv_excel.py` | CSV para Excel (D-024, SEG-5): `csv_para_excel`, `celda_segura`, `numero_decimal` y `respuesta_csv`; lo usan la lista de compras y el inventario |
| `inicio.py` | Pantalla de inicio (BUS-2): `resumen()` con las listas cortas del inicio, hasta `LIMITE` cada una, y las `cifras` del taller (R6, D-081). Las cuentas salen de `_cifras()` en una sola consulta, salvo «por comprar», que es el largo de la lista de compras (D-085). La plantilla arma una tarjeta (`core/parciales/tarjeta_inicio.html`) solo para lo que tiene algo (D-086) |
| `busqueda.py` | Búsqueda global (BUS-1, BUS-3): `buscar(texto)` devuelve los grupos con resultados, hasta `LIMITE` por grupo |
| `listas.py` | `contiene(texto, *campos)` (búsqueda sin mayúsculas ni tildes con `unaccent`, D-033: la usan todas las listas), `valores_de_filtros` (lo inválido vale `None`), `paginar` (`?pagina=`, 25 por página, con `pagina.rango` abreviado) y `LARGO_BUSQUEDA` |

## Rutas

| Ruta | Vista | Acceso | Métodos |
|---|---|---|---|
| `/` | `core.views.inicio`: los números del taller, los proyectos, los que se pueden armar, últimas entradas, pedidos por recibir y bajo su mínimo (BUS-2, `core/inicio.py`) | Con sesión | GET |
| `/entrar/` | `LoginView` de Django + `FormularioEntrar` | Pública | GET, POST |
| `/salir/` | `LogoutView` de Django | Con sesión | POST |
| `/salud/` | `core.views.salud` | Pública, sin caché | GET |
| `/admin/login/` | `core.views.admin_entrar` → `/entrar/?next=…` | Pública | GET |
| `/admin/` | Admin de Django | Staff | — |
| `/ayuda/nuevo/`, `/ayuda/<slug>/editar/`, `/ayuda/<slug>/quitar/`, `/ayuda/<slug>/notas/` | `core.ayuda_edicion` (D-078): temas propios (`TemaPropio`, slug fijo que no repite uno de archivo) y «Mis notas» de un tema de archivo (`NotaAyuda`; vacías, se quitan) | Con sesión | GET, POST |
| `/markdown/vista-previa/` | `core.editor_markdown.vista_previa` (D-076): el HTML saneado de un texto para la vista previa del editor (`static/js/editor_markdown.js`); hasta 100.000 caracteres, `no-store` | Con sesión | POST |
| `/etiquetas/nombres.json`, `/etiquetas/de/<componente\|proyecto>/<id>/` | `core.etiquetas` (D-075): los nombres para el selector (`static/js/etiquetas.js`, sin caché); cambiar solo las etiquetas desde la ficha (`{% editar_etiquetas %}`, en `core/templatetags/etiquetas.py`) | Con sesión | GET; POST |
| `/etiquetas/`, `/etiquetas/<id>/` (y `editar/`, `fusionar/`, `quitar/`) | `core.etiquetas` (D-074): la lista con cuentas, la página de una con sus componentes y proyectos; renombrar, fusionar (en una transacción) y quitar (solo la saca de lo que la lleva) | Con sesión | GET, POST |
| `/config/categorias/`, `/config/ubicaciones/`, `/config/tiendas/` (y `nueva/`, `<id>/`, `<id>/quitar/`) | `inventario.config` y `compras.config` (D-054): el árbol o la lista; crear, editar y mover; quitar solo lo vacío | Con sesión | GET, POST |
| `/config/categorias/ordenar/`, `/config/ubicaciones/ordenar/` | `inventario.config.ordenar` (D-055): guarda el orden de unas hermanas al soltar (HTMX); exige que sean todas las de un lugar | Con sesión | POST |
| `/config/ubicaciones/<id>/adjuntos/nuevo/` | `inventario.config.agregar_adjunto` (D-060): subir una foto o un documento a una ubicación; se ven en su página (`/config/ubicaciones/<id>/`) | Con sesión | GET, POST |
| `/inventario/` | `inventario.views.lista` | Con sesión | GET |
| `/inventario/<id>/existencias/<existencia>/ajustar/` | `inventario.views.ajustar`: salen o entran unidades de una existencia, con su motivo (INV-5, D-037, `inventario/servicios.py`) | Con sesión | GET, POST |
| `/inventario/csv/` | `inventario.views.lista_csv`: el inventario con los filtros de la lista, sin paginar, en CSV para Excel; una fila por componente (INV-8, D-033, `core/csv_excel.py`) | Con sesión | GET |
| `/inventario/<id>/` | `inventario.views.componente` (ficha) | Con sesión | GET |
| `/inventario/ubicaciones/` | `inventario.views.ubicaciones` (pestaña Ubicaciones, D-063) | Con sesión | GET |
| `/archivos/<id>/`, `/archivos/<id>/descargar/`, `/archivos/<id>/miniatura/` | `archivos.views.ver`, `descargar`, `miniatura` | Con sesión | GET |
| `/archivos/<id>/leer/` | `archivos.views.leer` (un `.md` formateado, D-061) | Con sesión | GET |
| `/archivos/<id>/principal/` | `archivos.views.principal` (la estrella, D-067) | Con sesión | POST |
| `/ayuda/`, `/ayuda/<slug>/`, `/mapa/` | `core.views.ayuda`, `ayuda_tema`, `mapa` (D-068) | Con sesión | GET |
| `/config/agentes/`, `historial/`, `<id>/revocar/` | `agentes.config` (D-069) | Con sesión, solo staff | GET, POST |
| `/api/v1/…` (13 de lectura y 3 de escritura; ver `ITERACION_13.md`) | `agentes.lectura` y `agentes.escritura` con `agentes.api.herramienta` (D-069) | **Con token**, sin sesión; escribir pide un token de escritura; cada llamada al historial | GET; POST (JSON) para escribir, nunca borrar |
| `/archivos/<id>/editar/`, `/archivos/<id>/quitar/` | `archivos.views.editar`, `quitar` (GET confirma, POST borra) | Con sesión | GET, POST |
| `/pedidos/` | `compras.views.lista` | Con sesión | GET (HTMX) |
| `/pedidos/<id>/` | `compras.views.pedido` (ficha) | Con sesión | GET |
| `/pedidos/nuevo/`, `/pedidos/<id>/editar/` | `compras.views.editar` | Con sesión | GET, POST |
| `/por-comprar/` | `compras.views.por_comprar` (lista, D-019) | Con sesión | GET |
| `/por-comprar/lista/` | `proyectos.views.lista_de_compras`: lista calculada (FAC-6, D-026), pestaña junto a lo anotado. Vive en `proyectos` (`urls_lista_de_compras.py`) porque `compras` no depende de `proyectos` | Con sesión | GET |
| `/por-comprar/lista/csv/` | `proyectos.views.lista_de_compras_csv`: la misma lista en CSV para Excel (`core/csv_excel.py`, D-024) | Con sesión | GET |
| `/por-comprar/anotar/<id del componente>/` | `compras.views.anotar_por_comprar` (crea o cambia la fila de ese componente) | Con sesión | GET, POST |
| `/por-comprar/<id>/quitar/` | `compras.views.quitar_por_comprar` | Con sesión | POST |
| `/pedidos/nuevo/?por_comprar=…` | `compras.views.editar`: pedido armado desde "por comprar"; al guardarlo, los que quedaron en el pedido salen de la lista, en la misma transacción | Con sesión | GET, POST |
| `/pedidos/<id>/recibir/` | `compras.views.recibir_pedido` → `compras.servicios.recibir` | Con sesión | GET, POST |
| `/pedidos/<id>/adjuntos/nuevo/` | `compras.views.agregar_adjunto` → `archivos.views.subir` | Con sesión | GET, POST |
| `/inventario/<id>/adjuntos/nuevo/` | `inventario.views.agregar_adjunto` → `archivos.views.subir` | Con sesión | GET, POST |
| `/inventario/<id>/documentos/` | `inventario.views.documentos`: usar un documento de otro componente (DOC-8, D-046) | Con sesión | GET, POST |
| `/inventario/<id>/documentos/<id del adjunto>/soltar/` | `inventario.views.soltar_documento`: dejar de usarlo; el documento sigue en su dueño | Con sesión | POST |
| `/inventario/nuevo/`, `/inventario/<id>/editar/` | `inventario.views.editar_componente`; con `?desde=<id>`, el nuevo parte como copia de otro (D-051, `inventario/clonar.py`) | Con sesión | GET, POST |
| `/config/` | `core.views.config` (D-052): el tema, enlaces a categorías, ubicaciones y tiendas, descargar la base y el admin (solo para el personal) | Con sesión | GET |
| `/descargar-base/` | `core.views.descargar_base` → `core.exportar_sqlite.exportar` (D-027): la base en SQLite, solo datos | Con sesión | POST |
| `/proyectos/<id>/materiales/` (costo) | La pestaña Materiales suma el costo estimado (PRY-6, D-039, `proyectos/costos.py`, sobre `compras/costos.py`); el Resumen muestra su total |
| `/proyectos/` | `proyectos.views.lista` (búsqueda, estado, etiqueta y «con lo disponible», FAC-2; cada fila dice cuánto falta; HTMX) | Con sesión | GET |
| `/proyectos/nuevo/`, `/proyectos/<id>/editar/` | `proyectos.views.editar` (etiquetas separadas por comas; portada entre las fotos del proyecto) | Con sesión | GET, POST |
| `/proyectos/<id>/` | `proyectos.views.proyecto`: pestaña Resumen (portada, descripción, repositorio, historial de estados) | Con sesión | GET |
| `/proyectos/<id>/objetivos/` | `proyectos.views.objetivos`: pestaña Objetivos y tareas, con el avance | Con sesión | GET |
| `/proyectos/<id>/objetivos/editar/` | `proyectos.views.editar_objetivos`: objetivos y tareas con `core/filas.py` | Con sesión | GET, POST |
| `/proyectos/<id>/materiales/` | `proyectos.views.materiales`: pestaña Materiales, con lo que falta para armarlo (`servicios.factibilidad`) | Con sesión | GET |
| `/proyectos/<id>/materiales/editar/` | `proyectos.views.editar_materiales`: materiales no instalados con `core/filas.py`; asignar se limita a lo disponible | Con sesión | GET, POST |
| `/proyectos/<id>/materiales/<id>/instalar/` | `proyectos.views.instalar_material` → `proyectos.servicios.instalar` | Con sesión | GET, POST |
| `/buscar/?q=` | `core.views.buscar`: búsqueda global sin tildes (BUS-1, BUS-3, D-033) en componentes, especificaciones, proyectos, bitácora, pedidos y archivos, agrupada por tipo (`core/busqueda.py`). Sección propia del menú | Con sesión | GET |
| `/bitacora/` | `proyectos.views.todas_las_bitacoras`: las entradas de todos los proyectos (BIT-8, D-028), con búsqueda (título, texto, síntoma, causa y solución) y filtros por tipo, proyecto y publicable (`proyectos.filtros`). Sección propia del menú; vive en `proyectos` (`urls_bitacora.py`) | Con sesión | GET |
| `/bitacora/nueva/` | `proyectos.views.elegir_bitacora`: elegir el proyecto para anotar; lleva a la entrada rápida de su pestaña (D-086) | Con sesión | GET |
| `/proyectos/<id>/bitacora/` | `proyectos.views.bitacora`: pestaña Bitácora, con la entrada rápida (BIT-9: tipo, texto y foto, todo o nada) y las entradas paginadas (con HTMX, solo la lista) | Con sesión | GET, POST |
| `/proyectos/<id>/bitacora/nueva/`, `<entrada>/editar/` | `proyectos.views.editar_entrada`: la entrada completa | Con sesión | GET, POST |
| `/proyectos/<id>/bitacora/<entrada>/` | `proyectos.views.entrada`: la entrada con sus fotos y archivos | Con sesión | GET |
| `/proyectos/<id>/bitacora/<entrada>/quitar/` | `proyectos.views.quitar_entrada`: confirmar y borrar la entrada con sus archivos | Con sesión | GET, POST |
| `/proyectos/<id>/bitacora/<entrada>/adjuntos/nuevo/` | Subir un archivo a la entrada (`archivos.views.subir`) | Con sesión | GET, POST |
| `/proyectos/<id>/archivos/` | `proyectos.views.archivos_proyecto`: pestaña Archivos | Con sesión | GET |
| `/proyectos/<id>/articulo/` | `proyectos.views.articulo`: pestaña Artículo, la vista previa del borrador para el blog (BLG-4) y qué queda fuera; con POST, anota dónde y cuándo se publicó (BLG-5, D-047, `FormularioPublicacion`) | Con sesión | GET, POST |
| `/proyectos/<id>/articulo/exportar/` | `proyectos.views.exportar_articulo` → `proyectos.articulo.exportar`: el `.zip` con `articulo.md`, `articulo.html`, `articulo.css`, `codigo.css` e `imagenes/` (D-030). `no-store`; hasta 10 MB se arma en memoria, más grande en un temporal | Con sesión | GET |
| `/proyectos/<id>/adjuntos/nuevo/` | `proyectos.views.agregar_adjunto` → `archivos.views.subir` | Con sesión | GET, POST |

## Flujo de una petición

```mermaid
flowchart TD
    A[Petición] --> B[SecurityMiddleware<br/>nosniff, referrer, COOP]
    B --> C[WhiteNoise<br/>¿estático? se entrega aquí]
    C --> D[Sesión, CSRF, autenticación]
    D --> E{LoginRequiredMiddleware<br/>¿vista pública o sesión?}
    E -->|No| F[302 a /entrar/?next=…]
    E -->|Sí| G[Mensajes, X-Frame-Options, CSP,<br/>HTMX, auditoría, axes]
    G --> H[Vista]
    H --> I[Plantilla + context processor del menú]
```

## Patrón de listas

La lista de inventario es el modelo para todas las listas (metodología §6):

```mermaid
sequenceDiagram
    participant U as Usuario
    participant N as Navegador + HTMX
    participant V as inventario.views.lista
    U->>N: Escribe en "Buscar" (o cambia un filtro)
    N->>V: GET /inventario/?q=…  (HX-Request)
    V->>V: FiltrosInventario → valores_de_filtros → filtrar_componentes → paginar
    V-->>N: parciales/lista.html: resultados + total fuera de banda
    N->>N: Reemplaza #resultados, cambia el texto de #total-resultados (role=status) y la URL
    N-->>U: El lector de pantalla anuncia el total; el foco sigue en "Buscar"
```

- **Sin JavaScript** es un formulario GET y enlaces normales: funciona igual, recargando la página.
- **`filtrar_componentes(valores)`** (`inventario/filtros.py`) es la única función de filtrado; la exportación (INV-8) la usará tal cual.
- Filtros: texto (nombre, modelo, fabricante, resumen), categoría y ubicación (incluyen lo que está dentro) y disponible (con o sin). Un valor inválido se ignora.
- **Consultas acotadas:** cantidades anotadas, categoría y ubicaciones con `select_related`, existencias con `Prefetch`. Un test vigila que el número de consultas no crezca con las filas.

## Plantillas

| Plantilla | Uso |
|---|---|
| `base_comun.html` | El `<head>` compartido: `htmx-config`, CSS, `tema.js` (sin `defer`, para aplicar el tema antes de pintar) y HTMX |
| `base.html` | Páginas con sesión: "Saltar al contenido", menú, botón de tema, salir, mensajes y `hx-headers` con el token CSRF |
| `base_simple.html` | Login y errores; no usa la sesión (la 500 se muestra sin contexto) |
| `entrar.html`, `bloqueado.html` | Login y bloqueo de `django-axes` |
| `400`, `403`, `403_csrf`, `404`, `500` | Errores en español, sin detalles internos |
| `parciales/campo.html`, `resumen_errores.html`, `mensajes.html` | Un campo con su error (también casillas), el resumen de errores (con enlaces a campos y a secciones de filas) y los mensajes |
| `parciales/migas.html` | Ruta de navegación desde `migas` = [(texto, url)] (`Componente.migas()`) y `actual` |
| `archivos/parciales/adjuntos.html`, `acciones.html` | "Fotos y documentos" en la ficha del dueño: galería de miniaturas (con su texto alternativo) y tabla de documentos, con descargar, editar y quitar. En la ficha del componente suma «Fotos de la bitácora» (`fotos_citadas`, D-043) |
| `archivos/parciales/galeria.html` | Galería de solo lectura (DOC-7, D-043): miniaturas con su origen (el proyecto o la entrada, con enlace) y fecha, de `archivos.views.galeria(filtro)`. La usan la pestaña Galería del proyecto y la ficha del componente |
| `archivos/formulario.html`, `quitar.html` | Subir o editar un adjunto (el campo acepta `image/*`: cámara o galería, D-018); confirmar antes de quitar |
| `parciales/paginacion.html` | Paginación común: enlaces normales que HTMX acelera, conservando los filtros (`{% querystring %}`) |
| `inventario/lista.html` y `inventario/parciales/` | La lista de inventario y sus fragmentos HTMX (`resultados`, `total`, `lista`) |
| `inventario/editar.html` | Formulario del componente (D-016): datos y tres secciones de filas (`inventario/formularios.py`: `SECCIONES`) |
| `parciales/filas.html`, `botones_guardar.html` | Secciones de filas y botones de un formulario con filas. La lógica está en `core/filas.py`: `filas()` crea el *formset*, `filas()` acepta un `formset` propio (p. ej., `FilasDeTareas`, que consulta una sola vez los objetivos para todas las filas). `formsets_de()` los arma con avisos opcionales por sección y filas iniciales propuestas (solo en GET), `guardar()` valida todo y guarda en una transacción (todo o nada), `contexto()` entrega lo que piden las parciales. La usan componentes y pedidos |
| `parciales/ordenar.html`, `estado_orden.html` y `static/js/ordenar.js` | Ordenar arrastrando (D-055, SortableJS en `static/vendor/sortable/`): asa y botones «Subir» y «Bajar» (ocultos sin JavaScript) en cada elemento de un `[data-ordenable]`. En las filas (`Seccion(ordenable=True)` y `core.filas.ConOrden`) renumera el campo orden, que se guarda con el formulario; en los árboles guarda al soltar. Sin JavaScript se ordena con el número |
| `parciales/dialogo_crear.html`, `core/parciales/catalogo_dialogo.html` y `static/js/crear_al_vuelo.js` | Crear al vuelo (D-056): `inventario.config.crear_al_vuelo(campo, catalogo)` pone junto al campo «Nueva categoría» o «Nueva ubicación» (`parciales/campo.html`). Con HTMX, `/config/<catálogo>/nueva/` entrega el formulario (con prefijo `nueva-`) para la ventana; al crear responde 204 con `HX-Trigger: bodega:creado` y las opciones nuevas, y el JavaScript recarga todas las listas `[data-catalogo]` (el buscador las vuelve a leer con `buscable:actualizar`). Sin JavaScript, el enlace abre Config en otra pestaña |
| `parciales/total.html`, `lista_htmx.html` | Total de una lista (`sustantivo`) y respuesta HTMX de una lista (`plantilla_resultados` + total fuera de banda). La usan inventario y pedidos |
| `compras/lista.html`, `pedido.html`, `editar.html`, `recibir.html`, `parciales/resultados.html`, `parciales/lineas.html` | Pedidos: lista con filtros, ficha con totales y adjuntos, formulario, recepción. Un pedido recibido muestra sus líneas fijas, con lo que llegó y dónde se guardó (D-021) |
| `proyectos/parciales/cabecera.html` | Cabecera de la ficha de un proyecto: migas, título, estado, Editar y las **pestañas como páginas propias** (PRY-7): `<nav>` con enlaces normales y `aria-current="page"` en la actual. `proyectos.views.PESTANAS` define cuáles hay; `_ficha()` arma el contexto común y, con `parcial=`, entrega solo un fragmento cuando HTMX lo pide |
| `proyectos/proyecto.html`, `objetivos.html`, `materiales.html`, `galeria.html` (D-043), `archivos.html`, `editar.html`, `editar_filas.html` (objetivos y tareas, materiales), `instalar.html`, `lista.html` | Pestañas Resumen, Objetivos y tareas, Materiales, Galería y Archivos. `parciales/proyectos_de_componente.html` va en la ficha del componente (FAC-5) (reutiliza `archivos/parciales/adjuntos.html`), formulario y lista |
| `compras/por_comprar.html`, `anotar_por_comprar.html` | Lista "por comprar" (casillas con `form="armar"` para no anidar formularios) y el formulario para anotar desde la ficha |
| `compras/parciales/compras_de_componente.html` | "Compras" en la ficha del componente (COM-5): pedido, cantidad, precio y enlace para volver a comprar |
| `proyectos/articulo.html`, `articulo/cuerpo.html`, `articulo/documento.html` y `articulo/articulo.css` | Vista previa del artículo. `cuerpo.html` es el artículo en sí, con los niveles de título como parámetro (`n`): la misma plantilla sirve para la vista previa y para el HTML exportado (`documento.html`, con `articulo.css`: lo mínimo para leerlo por sí solo). El Markdown lo arma `proyectos.articulo.markdown()` en Python; los títulos del texto se corren con `core.textos.correr_titulos_markdown` (sin tocar los bloques de código). Lo arma `proyectos/articulo.py` (`consulta()` y `armar()`): qué entra (solo lo publicable, nunca precios ni tiendas) está escrito en su docstring |
| `proyectos/todas_las_bitacoras.html` y `parciales/resultados_bitacora.html` | Todas las bitácoras: el patrón de las listas (filtros GET, HTMX, total anunciado), en tabla |
| `proyectos/bitacora.html`, `entrada.html`, `editar_entrada.html`, `quitar_entrada.html` | Bitácora (D-028). `parciales/entrada.html` es una entrada en una lista; `parciales/entradas.html`, la lista paginada; la etiqueta `{% tipo_entrada %}` muestra el tipo con ícono y texto (BIT-2), nunca solo con color |
| `inventario/componente.html` | La ficha: cuántos hay y dónde, especificaciones, explicación y notas (Markdown seguro) y enlaces externos (en otra pestaña, avisado) |

**Menú sin JavaScript:** no usa el menú colapsable de Bootstrap; en un celular las secciones se acomodan en dos líneas. El botón de tema aparece solo si hay JavaScript.

## Front-end

- Bootstrap 5.3.9, Bootstrap Icons 1.13.2, HTMX 2.0.11, Mermaid 12.4.1 (D-041) y las fuentes Atkinson Hyperlegible (D-084) en `static/vendor/`, sin CDN, verificados por SHA-512 y con huellas SHA-256 en [VERSIONES.md](../static/vendor/VERSIONES.md).
- `static/css/paleta.css` (D-084): los colores y la letra del estilo Material, claro y oscuro, como roles (`--bodega-*`) conectados a las variables de Bootstrap. El claro vale también sin JavaScript. Todo color nuevo sale de un rol.
- `static/css/relieve.css` (D-084): la forma en relieve (radios, sombras y bordes, sin colores propios). Una sección que deba verse como tarjeta usa `.card`; las tablas toman el relieve solas.
- `static/css/codigo.css`: los colores del código, generado por `core.textos.css_del_codigo()`.
- `static/css/bodega.css`: estilos propios, incluidos los ajustes de contraste de Bootstrap.
- `static/js/tema.js`: tema claro, oscuro o automático, guardado en `localStorage`; desde la iteración 11 se elige en Config, con tres opciones que el script muestra (D-052).
- `static/js/desplegables.js` (D-052): los `<details data-desplegable>` (como «+ Nuevo») se cierran con Escape, devolviendo el foco, o con un clic fuera.
- `static/js/listas.js`: después de un cambio de página con HTMX, el foco va al elemento que indica `data-enfocar` (el título "Resultados").
- `static/js/soltar_archivo.js` (D-049): un `<input type="file" data-soltar>`, si es el único de la página, recibe el archivo que se suelta en cualquier parte de ella; si `data-soltar` nombra el campo del título y este está vacío, lo llena con el nombre del archivo sin su extensión. Lo usan la subida de adjuntos y la entrada rápida de la bitácora.
- `static/js/buscador.js` (D-050): cada `<select data-buscable>` (`core.formularios.buscable()`) se cambia por un cuadro que filtra sus opciones al escribir, sin tildes, con el patrón «combobox» de ARIA 1.2; el `<select>` oculto es lo que se envía. Lo usan la categoría y la ubicación del componente, el componente de líneas de pedido y materiales, y la ubicación al recibir.

## Seguridad

| Medida | Dónde |
|---|---|
| Sesión obligatoria en toda vista; públicas solo `/entrar/` y `/salud/` | `LoginRequiredMiddleware`, `@login_not_required` |
| Una sola puerta de entrada: `/admin/login/` lleva a `/entrar/` con `next` validado | `core.views.admin_entrar` |
| Fuerza bruta: 5 intentos bloquean usuario + IP por 1 hora | `django-axes` |
| Contraseñas de 12 caracteres o más | `AUTH_PASSWORD_VALIDATORS` |
| CSP estricta, sin `unsafe-inline` ni `unsafe-eval`; HTMX sin `eval` ni scripts. Única excepción: el marco de los diagramas (`/diagramas/marco/`) permite estilos en línea, que Mermaid necesita, y solo lo puede contener una página de Bodega (D-041) | `django-csp`, `htmx-config`, `core.views.marco_diagramas` |
| Markdown del usuario sanitizado con lista blanca; nunca `\|safe` sobre texto del usuario | `core/textos.py` (`nh3`) |
| Enlaces solo `http`/`https` | `CampoURL` |
| `X-Frame-Options: DENY`, `nosniff`, `Referrer-Policy: same-origin`, COOP | `settings.py` |
| Cookies `HttpOnly` con nombre propio (D-077); sesión de 30 días (D-079) | `settings.py` |
| No arranca con una clave de ejemplo o corta (salvo `DEBUG=True`) | `settings.py` |
| `Host` permitido solo si está en `DJANGO_ALLOWED_HOSTS` | `settings.py`, `.env` |
| Auditoría de usuarios y grupos, sin contraseña ni último acceso; de solo lectura en el admin | `django-auditlog` |
| Adjuntos revisados por su **contenido** y no solo por la extensión; hasta 50 MB | `archivos/revision.py` |
| Imágenes **reprocesadas** desde cero: sin EXIF (ni GPS), orientación aplicada, como máximo 4096 px; bombas de descompresión rechazadas (80 MP) | `archivos/revision.py` (Pillow) |
| Nombre en disco generado (`adjuntos/AAAA/MM/<uuid>.<ext>`); el del usuario nunca toca el disco | `archivos/models.py` |
| Adjuntos sin URL pública: solo por vistas con sesión, `Cache-Control: no-store`; SVG y código siempre como descarga | `archivos/views.py`, D-017 |
| Un archivo de más de 50 MB se corta **mientras llega**: el resto se descarta sin escribirlo en `/tmp` (memoria del contenedor) | `archivos/subidas.py`, `FILE_UPLOAD_HANDLERS` |
| Un archivo subido sin sesión se descarta al recibirlo, porque CSRF lee el formulario antes de exigir la sesión; `/tmp` tiene un tope de 512 MB (D-087) | `archivos/subidas.py`, `compose.yaml` |
| El historial de agentes limpia y recorta lo que anota; sin token no guarda lo enviado y limita por IP (D-087) | `agentes/api.py` |
| Pillow solo interpreta JPG, PNG y WebP (D-087) | `archivos/revision.py` |
| Texto alternativo obligatorio en imágenes, al subir y al editar (ACC-3) | `archivos/formularios.py` |
| Archivos con permisos 640 y carpetas 750 | `STORAGES['default']` |
| PostgreSQL solo en `127.0.0.1` | `compose.yaml` |
| Sin HTTPS: riesgo aceptado en la red de la casa | [DECISIONES.md](DECISIONES.md#riesgos-aceptados) |

`check --deploy` no da avisos; los cuatro de HTTPS están silenciados a propósito (D-012).

## Modelo de datos

Todos los modelos propios heredan de `ModeloBase` y quedan en la auditoría. El modelo completo propuesto está en el PRD §6.

```mermaid
erDiagram
    Categoria ||--o{ Categoria : "contiene"
    Categoria ||--o{ Componente : "clasifica"
    Componente ||--o{ Especificacion : "tiene"
    Componente ||--o{ Enlace : "tiene"
    Componente ||--o{ Existencia : "se guarda en"
    Ubicacion ||--o{ Ubicacion : "contiene"
    Ubicacion ||--o{ Existencia : "guarda"
    Componente ||--o{ Adjunto : "tiene"
    Tienda ||--o{ Pedido : "vende"
    Pedido ||--|{ LineaPedido : "incluye"
    Componente ||--o{ LineaPedido : "se compra en"
    Componente ||--o| PorComprar : "se quiere"
    Pedido ||--o{ Adjunto : "tiene"
    Proyecto ||--o{ Adjunto : "tiene"
    Proyecto |o--o| Adjunto : "portada"
    Proyecto }o--o{ Etiqueta : "lleva"
    Proyecto ||--o{ CambioEstado : "historial"
    Proyecto ||--o{ Objetivo : "busca"
    Proyecto ||--o{ Tarea : "requiere"
    Objetivo |o--o{ Tarea : "agrupa"
    Proyecto ||--o{ Material : "necesita"
    Componente ||--o{ Material : "se usa en"
    Componente ||--o{ AjusteInventario : "cambia"
    Componente ||--o{ Equivalencia : "equivale (par)"
    Proyecto ||--o{ Relacion : "se relaciona (par)"
    Material |o--o{ AjusteInventario : "instalación"
    Proyecto ||--o{ EntradaBitacora : "registra"
    EntradaBitacora ||--o{ Adjunto : "tiene"
```

| Modelo | Notas |
|---|---|
| `Categoria`, `Ubicacion` | Heredan de `Jerarquia` (abstracta): nombre, padre, orden; `ruta` ("Estante A › Caja 1"); sin ciclos; nombre único entre hermanas, también en el primer nivel. `en_orden_de_arbol()` y `con_descendientes(pk)`, con una sola consulta. Las categorías iniciales vienen de la migración `0002` |
| `Componente` | Ficha de catálogo; `activo` para desactivar sin borrar; `cantidad_minima` opcional (INV-7); `etiquetas` (CAT-4, D-038). `Componente.objects.activos()` y `.con_cantidades()` (anota `total`, `en_buen_estado`, `asignado` y `disponible`) |
| `Especificacion` | Nombre, valor y unidad; se borra con su componente |
| `Enlace` | Título y `CampoURL`; se borra con su componente |
| `Equivalencia` | Un par de componentes que se reemplazan entre sí, con nota (CAT-8, D-044). Se guarda una vez, con el menor `pk` en `componente_a` (restricción en la base) y único; sin cadenas. Se borra con cualquiera de los dos |
| `Existencia` | Componente, ubicación, estado (nuevo, usado, dañado, para repuesto) y cantidad. Única por componente + ubicación + estado |
| `Adjunto` | Título, tipo (foto, diagrama, datasheet, comprobante, captura…), texto alternativo, publicable, archivo y miniatura. `forma` (imagen, PDF o solo descarga), extensión, tipo MIME y tamaño los decide la revisión, no el usuario. Su dueño es un componente, un pedido, un proyecto o una entrada de bitácora, solo uno (`archivos.models.DUENOS`; la restricción se arma desde esa lista) (restricción `adjunto_con_un_solo_dueno`, D-005). Al borrarlo se borran sus archivos, solo si la transacción se confirma |

| `Tienda` | Nombre único y sitio web. AliExpress, Amazon y Mercado Libre vienen de la migración `compras.0002` |
| `Pedido` | Tienda, vendedor, número de orden, fechas, estado, moneda (CLP o USD), envío, impuestos (2 decimales, en la moneda del pedido) y total pagado en CLP (entero, D-003). `subtotal()` y `total()` se calculan desde las líneas |
| `LineaPedido` | Componente, cantidad, precio unitario, enlace del producto, variante y nota. `cantidad_recibida` y `ubicacion_recibida` las llena la recepción (D-021) |
| `PorComprar` | Una fila por componente: cantidad y nota (D-019) |
| `AjusteInventario` | Componente, ubicación, estado, diferencia (nunca 0) y motivo; opcionalmente el material que lo causó. Solo lectura en el admin (INV-5, D-022) |
| `Etiqueta` | Nombre, único sin distinguir mayúsculas (D-025) |
| `Proyecto` | Nombre único, resumen, descripción (Markdown), estado (idea, en planificación, en curso, en pausa, funcionando, abandonado), repositorio, etiquetas y portada (una foto adjunta del mismo proyecto, D-023). **Sin fechas límite**: al guardar un cambio de estado crea un `CambioEstado` |
| `Relacion` | Un par de proyectos relacionados, con nota libre (PRY-9, D-045). Como `Equivalencia`: una vez, con el menor `pk` primero, y único; se borra con cualquiera de los dos |
| `CambioEstado` | Estado anterior y nuevo; la fecha es `creado` (PRY-2) |
| `Objetivo`, `Tarea` | Texto o título, estado y orden; una tarea puede ligarse a un objetivo del mismo proyecto |
| `EntradaBitacora` | Proyecto, fecha y hora (editable), tipo (avance, error, acierto, aprendizaje, decisión, nota), título opcional (si falta, `resumen` usa la primera línea del texto), texto en Markdown, síntoma, causa y solución (solo en errores, BIT-5) y publicable (por defecto, no). La más reciente primero (D-028) |
| `Material` | Componente, cantidad, rol, situación (considerado, asignado, instalado) y nota (D-022). En el admin la situación es de solo lectura: instalar descuenta con un ajuste |

**Cantidades (calculadas, no guardadas):** `total` suma todas las existencias; `en_buen_estado`, las nuevas y usadas (D-015); `asignado`, lo reservado en proyectos no abandonados; `disponible` = en buen estado − asignado (D-022), y puede quedar bajo 0 si se daña una pieza ya asignada. Cada suma es una subconsulta: con joins, existencias y materiales se multiplicarían.

**Borrado:** `PROTECT` impide borrar una categoría con componentes, una ubicación con existencias un componente con existencias, adjuntos, compras o en "por comprar", y una tienda con pedidos. Borrar un pedido borra sus líneas. Lo normal es desactivar el componente.

Además están los modelos de Django (usuarios, sesiones), de `django-axes` (intentos de acceso) y de `django-auditlog` (auditoría).

## Pruebas

| Qué | Dónde |
|---|---|
| Tests (`pytest`) | `test_files/test_*.py`, con `conftest.py` |
| Adjuntos en los tests | Carpeta temporal por test (`conftest.py`): nunca `data/media` |
| Revisión en navegador (Playwright + axe-core) | `test_files/revision_navegador.py` con `ajustes_revision.py` (base `bodega_pruebas`; adjuntos en una carpeta temporal que se vacía en cada corrida) |
| Descarga verificada de bibliotecas | `test_files/descargar_vendor.py` |
| Bibliotecas que solo usan las pruebas (axe-core) | `test_files/vendor/` |
