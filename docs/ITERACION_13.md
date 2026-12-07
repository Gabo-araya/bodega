# Iteración 13 — Conectar un agente de IA (MCP)

| | |
|---|---|
| **Estado** | Cerrada el 2026-12-06 |
| **Decisiones** | D-069, D-070, D-071 |

## Objetivo

Que un agente de IA como Claude Code consulte Bodega (y, en un segundo momento, cree y edite sin eliminar), con **un historial de todo lo que hace** y un acceso que el usuario controla y revoca.

## Pedido y evaluación

| N° | Pedido | Qué había | Dificultad |
|---|---|---|---|
| P1 | Un servidor MCP pequeño, con token de solo lectura, y que queden registradas todas las acciones del agente en un historial | Nada: Bodega solo tenía páginas para personas, con sesión | Media: una API JSON con tokens, el historial y el servidor MCP |
| P2 | Después, crear y editar sin eliminar (elegido: «Lectura primero, escritura después») | — | Media |

## Decisiones del usuario

1. **Orden:** cerrar la 12 y hacer el MCP en la 13; las etiquetas, en la 14.
2. **Acceso:** «Lectura primero, escritura después (Recomendado)», siempre con historial y sin eliminar.
3. **Dónde corre Claude Code:** en el M720q por ahora (el mismo equipo de Bodega); quizás también en el notebook, por el WiFi de la casa.

## Diseño

- **App `agentes`** (D-069):
  - `TokenAgente`: nombre, permiso (solo lectura, o lectura y escritura), un prefijo visible para reconocerlo y la **huella SHA-256** del token; nunca el token. Se muestra una sola vez al crearlo. Se **revoca**, no se borra: su historial queda.
  - `AccionAgente`: cada llamada del agente, con cuándo, qué token, qué herramienta, sus parámetros, la respuesta (código y resumen), la IP y cuánto tardó. No se edita ni se borra desde Bodega.
  - En Config › **Agentes** (solo staff): crear y revocar tokens y ver el historial.
- **API** en el mismo Django y contenedor, bajo `/api/v1/`: JSON, autenticada con `Authorization: Bearer <token>` (sin sesión ni cookies, así que sin CSRF), un límite de peticiones por minuto por token y cada llamada al historial, también las rechazadas.
- **Servidor MCP** en Python (`mcp_bodega/`), fuera del contenedor: Claude Code lo lanza al usarlo (`claude mcp add`). Solo conoce la dirección de Bodega y el token (en una variable de entorno, nunca en el repositorio); no tiene acceso a la base.
  - **En el M720q**, por `http://localhost:8001`: el token no sale del equipo.
  - **Desde el notebook**, por `http://<IP del M720q>:8001`, sin HTTPS (D-012): el token viaja por el WiFi de la casa. Para un token de solo lectura el riesgo es bajo; uno de escritura conviene usarlo solo en el M720q, o con HTTPS si D-012 cambia.

## Plan por pasos

| Paso | Contenido | Estado |
|---|---|---|
| 1 | Tokens e historial: modelos, Config › Agentes (crear, mostrar una vez, revocar) e historial | Hecho |
| 2 | API de lectura: buscar, componente, dónde está, qué hay en una ubicación, por comprar, pedidos en camino, proyecto y su bitácora, ayuda; cada llamada al historial, con límite por minuto | Hecho |
| 3 | Servidor MCP de lectura, registro en Claude Code (M720q y notebook) y prueba real | Hecho |
| 4 | Escritura sin eliminar: anotar por comprar, entrada de bitácora y ajustar una cantidad con motivo, con un token de escritura | Hecho |
| 5 | El MCP de escritura, la ayuda y el mapa al día | Hecho (falta la prueba real con un token de escritura) |
| 6 | Revisión en navegador, documentación y cierre | Hecho |

## Resultado de cada paso

### Paso 1 — Tokens e historial

- **Archivos:** app nueva `agentes` (`models.py`: `TokenAgente`, `AccionAgente`, `huella`; `admin.py`, solo para mirar; `config.py`: `lista`, `revocar`, `historial`, `solo_staff`), migración `agentes/0001_tokens_e_historial`; rutas en `core/urls_config.py`; plantillas `agentes/lista.html`, `agentes/revocar.html`, `agentes/historial.html` y `agentes/parciales/historial_resultados.html`; tarjeta en `core/config.html`; `core/formularios.py` (los `RadioSelect` con `form-check-input`); `test_files/test_iteracion_13_tokens.py`.
- **Cómo es:** el token es `bdg_` y 43 caracteres al azar (`secrets.token_urlsafe(32)`); se guarda su huella SHA-256 (sin sal: es largo y al azar) y los primeros 12 caracteres para reconocerlo. La respuesta que lo muestra no redirige y va con `Cache-Control: no-store`. El historial es una lista HTMX con filtros por token y resultado.
- **Seguridad:** solo staff (403 para los demás, también al crear); sin borrar tokens ni acciones (el admin no lo permite: `PROTECT` y sin permiso de borrar).
- **Revisión en navegador:** 333 páginas, 0 problemas (nuevas: agentes, historial, revocar y el token recién creado). Capturas revisadas (claro y celular).
- **Tests:** 830 pasan (10 nuevos); `ruff` limpio; migración aplicada en la base real; `check --deploy` sin avisos.

### Paso 2 — API de lectura

- **Archivos:** `agentes/api.py` (el decorador `@herramienta`: token, método, permiso, límite, historial y respuesta JSON; `ErrorApi`), `agentes/lectura.py` (13 herramientas), `agentes/urls.py` y `core/urls.py` (`/api/v1/`); `test_files/test_iteracion_13_api.py`.
- **Herramientas** (todas GET, con la `url` de la página en cada respuesta):

| Herramienta | Ruta | Qué devuelve |
|---|---|---|
| `indice` | `/api/v1/` | La lista de herramientas |
| `buscar` | `/api/v1/buscar/?q=` | La búsqueda global, también la ayuda |
| `componentes` | `/api/v1/componentes/?q=&categoria=&ubicacion=&etiqueta=&stock=` | Componentes activos con cuántos hay y dónde (los mismos filtros del inventario) |
| `componente` | `/api/v1/componentes/<id>/` | La ficha: cantidades por ubicación, especificaciones, archivos, equivalentes, compras, proyectos, explicación y notas |
| `ubicaciones` | `/api/v1/ubicaciones/?q=` | El árbol con cuántos componentes tiene cada una |
| `ubicacion` | `/api/v1/ubicaciones/<id>/` | Qué hay ahí, con lo de adentro |
| `por_comprar` | `/api/v1/por-comprar/` | La lista de compras: cuánto comprar y por qué |
| `pedidos` | `/api/v1/pedidos/?todos=1` | Los por recibir (o todos), con sus líneas |
| `proyectos` | `/api/v1/proyectos/?q=&estado=&etiqueta=&armar=` | Los proyectos (los mismos filtros de la lista) |
| `proyecto` | `/api/v1/proyectos/<id>/` | Objetivos, tareas, materiales y qué falta para armarlo |
| `bitacora` | `/api/v1/proyectos/<id>/bitacora/` | Sus entradas, la más reciente primero |
| `ayuda`, `ayuda_tema` | `/api/v1/ayuda/`, `/api/v1/ayuda/<tema>/` | Los temas de la ayuda y su texto |

- **Seguridad:** solo con `Authorization: Bearer <token>`; la sesión del navegador no sirve (test). Sin cookies, sin CSRF que pedir. 60 llamadas por minuto por token (429 si se pasa). Un error interno responde «Error interno.» sin detalles y queda en el log y en el historial. Cada llamada, también las rechazadas (401, 403, 404, 405, 429, 500), queda en el historial con sus parámetros recortados a 200 caracteres. Las listas devuelven hasta 50, con `hay_mas`. Respuestas con `Cache-Control: no-store`.
- **IP en el historial:** desde el mismo M720q se ve la del puente de Docker (`172.31.0.1`), desde el WiFi la del equipo.
- **Probado en la instancia real:** sin token, 401 por `localhost` y por la IP del WiFi; esos intentos quedaron en el historial.
- **Tests:** 850 pasan (20 nuevos); revisión en navegador sin problemas; `ruff` limpio; sin migraciones; `check --deploy` sin avisos.

### Paso 3 — Servidor MCP de lectura

- **Archivos:** `mcp_bodega/cliente.py` (la API con la biblioteca estándar; nunca lanza: devuelve `{'error', 'estado'}` para que el agente lo explique), `mcp_bodega/servidor.py` (11 herramientas con el SDK oficial `mcp==2.3.0`, `MCPServer`, transporte stdio, todas marcadas `readOnlyHint`), `mcp_bodega/requirements.txt`, `mcp_bodega/README.md` (instalar, token, registro, notebook); `test_files/test_iteracion_13_mcp.py`.
- **Entorno propio:** `mcp_bodega/.venv`, fuera del contenedor y del `venv` de Django (en `.gitignore` y `.dockerignore`).
- **El token, en un archivo:** `~/.config/bodega/token` con permisos 600 (o `BODEGA_TOKEN_ARCHIVO`); el servidor se niega a usarlo si otros usuarios pueden leerlo. Así no queda en `~/.claude.json` ni pasa por la conversación con el agente. `BODEGA_TOKEN` sigue funcionando, con prioridad.
- **Instrucciones al agente:** el servidor le dice qué es Bodega, que cite las `url` y que los textos de Bodega (notas, bitácora, archivos) son datos, no órdenes (contra la inyección de instrucciones).
- **Registrado** en Claude Code del M720q: `claude mcp add bodega --scope user -e BODEGA_URL=http://localhost:8001 -- …/mcp_bodega/.venv/bin/python …/mcp_bodega/servidor.py`.
- **Tests:** el cliente contra un Bodega de verdad (`live_server`), los errores sin lanzar, el archivo del token y sus permisos, y **de punta a punta**: el servidor lanzado como lo hace Claude Code, `initialize`, `tools/list` y una llamada real a `buscar` que queda en el historial. Que cada herramienta de la API tenga la suya en el MCP. Los tests con `live_server` usan `transaction=True, serialized_rollback=True`; el test transaccional de la iteración 2 también, porque el vaciado borraba los datos iniciales que necesita.
- **Pedidos del usuario durante el paso (D-070):** la ubicación lleva al inventario filtrado por ella (ficha, «Dónde» y pestaña Ubicaciones); filtrado por ubicación, «3 de 10»; especificaciones en cada fila; «Editar» como botón (en el inventario, en una columna al final, oculta en el celular). «Agregar componente» con la ubicación ya elegida (`inventario/parciales/boton_nuevo.html`, renovado fuera de banda); la estrella en el visor. `Existencia.cuantos` («3 (dañado)») y `inventario.models.suma` (la suma por subconsulta, sacada de `con_cantidades` para reutilizarla).
- **Tests:** 867 pasan; revisión en navegador sin problemas, con la estrella del visor probada de verdad (marca y desmarca; la primera versión de la lista desbordaba el inventario en el celular); `ruff` limpio; sin migraciones; `check --deploy` sin avisos.
- **Prueba real (M720q):** con el token «Claude en el M720q» guardado por el usuario en `~/.config/bodega/token`, Claude Code usó `componentes` («esp32»: 4, con su caja), `proyectos`, `ubicaciones`, `que_hay_en` (incluye las bolsas de adentro) y `por_comprar`; todo quedó en el historial. La primera conexión falló porque la sesión arrancó antes de guardar el token: se arregla con `/mcp` › Reconnect (anotado en el README). Encontró que la `url` de una ubicación llevaba a Config: ahora lleva al inventario filtrado (D-070).

### Entre los pasos 3 y 4 — Coherencia (D-071) y revisión

- **Hecho:** conteos de Ubicaciones con lo de adentro; columna «Acciones» en inventario, ubicaciones, proyectos, pedidos, bitácora y tokens; la galería lleva a lo que hay en la ubicación; «Limpiar filtros» en todas las listas vacías. 874 tests; revisión en navegador sin problemas (corrigió contraste y desborde de la tabla de tokens).
- **Revisión de coherencia y usabilidad** (propuestas, pendientes de que el usuario elija):

| # | Hallazgo | Propuesta |
|---|---|---|
| R1 ✔ | Una ubicación no tiene página propia: su «ficha» es el inventario filtrado, que no muestra su foto, descripción ni las de adentro; su página de Config es solo para editar | Encabezado en `/inventario/?ubicacion=N`: ruta con migas, foto principal (visor), descripción, ubicaciones de adentro como enlaces, «Editar» y «Agregar foto» |
| R2 | Las ubicaciones se manejan en dos lugares: Config › Ubicaciones (árbol, ordenar, quitar) e Inventario › Ubicaciones (lista) | Que Config › Ubicaciones sea solo «ordenar el árbol», y crear, editar y fotos se hagan desde la pestaña del inventario |
| R3 | Ajustar una cantidad exige entrar a la ficha | «Ajustar» en la columna «Acciones» del inventario (con una sola existencia, directo; con varias, la ficha en «Cuántos hay y dónde») |
| R4 | Fechas con cinco formatos («6 dic 2026», «6 de diciembre de 2026», con y sin hora) | Un filtro `fecha` y otro `fecha_hora` en `core`: largo en fichas, corto en listas |
| R5 | En las tablas de las páginas de detalle (archivos, existencias) las acciones son enlaces de texto; en las listas, botones | Dejarlo así (el usuario pidió no tocar el detalle) o pasarlas a botones pequeños |
| R6 | El inicio no dice cuánto hay ni avisa de lo pendiente de un vistazo | Una fila de números: componentes, unidades, por comprar, pedidos en camino, proyectos en curso (cada uno un enlace) |
| R7 | En el celular no se edita desde las listas (columna oculta) | Aceptado: se edita desde la ficha. Revisar si se extraña |
| R8 | Sin respaldos automáticos (D-036): un disco que falla se lleva todo | Un `pg_dump` y `data/media` diarios a otro disco con `cron`/systemd y rotación de 7 días; probar la restauración |
| R9 | El token de los agentes viaja sin cifrar desde el notebook (D-012) | Caddy con `tls internal` delante de Bodega cuando se use desde el notebook o se agregue escritura |
- **Elegido por el usuario:** R1 (hecho: encabezado de la ubicación en el inventario filtrado). Las demás quedan anotadas («Ninguna por ahora» en buenas prácticas). También pidió que clonar traiga las ubicaciones del original (hecho). 877 tests; revisión en navegador sin problemas, con la página nueva `inventario-en-una-ubicacion`.
- **Lista vieja al volver:** el usuario creó una ubicación y no la vio en la pestaña. El servidor sí la entregaba: el navegador mostraba una copia (historial de HTMX o bfcache). Corregido (D-071, punto 7); la revisión en navegador ahora espera la recarga al ir Atrás. 878 tests.

### Paso 4 — Escritura sin eliminar

- **Archivos:** `agentes/escritura.py` (3 herramientas), `agentes/api.py` (`cuerpo`: JSON; `validar`: el formulario de la página o 400 con sus `errores` por campo; límite de escrituras; autor en la auditoría), `agentes/urls.py`; `test_files/test_iteracion_13_escritura.py`.

| Herramienta | Ruta (POST, JSON) | Usa |
|---|---|---|
| `anotar_por_comprar` | `/api/v1/por-comprar/anotar/` `{componente, cantidad, nota}` | `FormularioPorComprar`: anota o cambia (dice `ya_estaba`) |
| `nueva_entrada` | `/api/v1/proyectos/<id>/bitacora/nueva/` `{tipo, titulo, texto, sintoma, causa, solucion, componentes, objetivos, tareas, fecha}` | `FormularioEntrada`: citas solo del proyecto; sin fecha, ahora; **nunca publicable** |
| `ajustar` | `/api/v1/existencias/<id>/ajustar/` `{sentido, cantidad, motivo, nota}` | `FormularioAjuste` y `servicios.ajustar` (existencia bloqueada); la **nota es obligatoria** para un agente |

- **Reglas:** solo con un token de **escritura** (uno de lectura: 403, y queda en el historial). Nada borra: ni DELETE ni «quitar» (test). Además del límite general, 10 cambios por minuto por token (429). Lo que cambia queda en la **auditoría a nombre de quien creó el token** (`auditlog.set_actor`, con la IP), y la llamada en el historial de agentes con lo que se envió (recortado), aunque falle. Responde 201 al crear o cambiar.
- **Lectura:** cada existencia trae su `existencia_id` (en `componentes` y en la ficha), para poder ajustarla.
- **Probado en la instancia real:** el token de lectura del usuario recibió 403 al intentar anotar por comprar; el intento quedó en el historial y no se anotó nada.
- **Tests:** 896 pasan (18 nuevos); revisión en navegador sin problemas; sin migraciones; `check --deploy` sin avisos.

### Paso 5 — MCP de escritura, ayuda y mapa

- **Servidor MCP** (`mcp_bodega/servidor.py`, reescrito): `crear_servidor(escribe)` registra las 11 de lectura (`readOnlyHint`) y, solo si el token es de escritura, `anotar_por_comprar`, `nueva_entrada` y `ajustar` (`readOnlyHint=False`, `destructiveHint=False`). Al arrancar pregunta al índice de la API qué puede hacer el token (`/api/v1/` ahora trae `token: {nombre, permiso}`); ante un error, no escribe. Las instrucciones al agente cambian: con escritura, «cambie algo solo cuando el usuario lo pida, diga qué va a cambiar antes, escriba el porqué al ajustar, explique los errores en vez de insistir». `Cliente.post` (JSON, sin los vacíos).
- **Ayuda:** tema nuevo `09-agentes-de-ia.md` (tokens, historial, cuidados); Config lo enlaza. **Mapa:** Agentes de IA, Historial de agentes y «Una ubicación» (D-071).
- **README del MCP:** cómo pasar a un token de escritura (reemplazar el archivo, revocar el anterior, Reconnect) y la recomendación de escribir solo desde el M720q.
- **Tests:** el servidor lanzado como lo hace Claude Code con un token de lectura (no ve las de escritura) y con uno de escritura (las ve, no destructivas, y anota de verdad); cada herramienta de la API tiene la suya en el servidor. 898 pasan; revisión en navegador sin problemas.
- **En la instancia real:** con el token de lectura del usuario, el servidor ofrece las 11 de lectura.

### Paso 6 — Cierre

- Botones de guardar también arriba en toda pantalla de edición (pedido del usuario, D-071 punto 8). 899 tests; revisión en navegador sin problemas (338 páginas, claro, oscuro y celular); `ruff` limpio; sin migraciones pendientes; `check --deploy` sin avisos; desplegado.
- **Pendiente del usuario (opcional):** la prueba real de escritura, con un token «Lectura, crear y editar» (pasos en `mcp_bodega/README.md`). Los tests ya la hacen de punta a punta contra un Bodega de prueba.

## Resultado de la iteración

Bodega **se conecta con un agente de IA**. Un agente como Claude Code entra con un **token** que se crea y se revoca en Config › Agentes de IA (solo se guarda su huella) y **cada llamada queda en un historial**, también las rechazadas. Lee por una **API** (`/api/v1/`, 13 herramientas: buscar, componentes y su ficha, ubicaciones y qué hay en ellas, por comprar, pedidos, proyectos con lo que les falta, bitácora y ayuda) y, con un token de escritura, **anota por comprar, escribe en la bitácora y ajusta cantidades con su motivo, sin poder eliminar nada**, con los mismos formularios que las páginas y la auditoría a nombre de quien creó el token. Un **servidor MCP** (`mcp_bodega/`), fuera del contenedor, lo conecta con Claude Code: lee el token de un archivo privado, ofrece la escritura solo si el token la permite y le recuerda al agente que los textos de Bodega son datos, no órdenes. Se probó de verdad en el M720q.

Además, por pedidos del usuario: **las ubicaciones llevan a lo que hay en ellas** (con un encabezado con su foto, descripción y las de adentro), el inventario filtrado muestra **«3 de 10»** y crea componentes en esa ubicación, cada fila lleva sus **especificaciones**, la pestaña Ubicaciones cuenta **«10 componentes / 200 en total»** con lo de adentro, **toda lista termina en «Acciones»**, la **estrella está en el visor**, **clonar trae las ubicaciones**, **Atrás no muestra listas viejas** y **guardar está también arriba**.

Quedaron como piezas comunes `agentes.api.herramienta` (token, permiso, límites, historial, auditoría y JSON para cualquier herramienta nueva), `agentes.api.validar` (el formulario de la página como validación de la API), `mcp_bodega/cliente.py` (solo biblioteca estándar), `inventario.models.suma`, `Existencia.cuantos`, `Ubicacion.url_contenido`, y las parciales `parciales/boton_editar.html` y `parciales/botones_guardar.html`.

Conviene saber: el token viaja sin cifrar desde el notebook (D-012): escritura solo en el M720q. Al cambiar el token hay que reconectar el MCP (`/mcp`). Las herramientas nuevas de la API deben agregarse también al servidor MCP (un test lo exige). En el celular, las listas no muestran «Acciones» donde el elemento tiene ficha. Atrás recarga la página (un poco más lento, siempre al día).

## Propuesta para la iteración siguiente

- **Iteración 14 — Etiquetas navegables** (ya acordada): su propia página con todo lo que la lleva (componentes y proyectos), editables en Config (renombrar, fusionar, quitar las vacías), un **selector buscable con crear al vuelo** en los formularios y editar desde la ficha; el MCP podrá filtrar por etiqueta por nombre.
- **De la revisión de coherencia** (sin elegir todavía): R3 ajustar desde la lista, R6 números en el inicio, R4 fechas uniformes, R2 ubicaciones en un solo lugar, **R8 respaldos automáticos (recomendado pronto)** y R9 HTTPS en la casa.
- **Más adelante (P13):** editar la ayuda desde Bodega con un editor de Markdown simple.

Pregunta para el usuario antes de la 14: ¿las etiquetas se comparten entre componentes y proyectos (una sola lista) o cada uno tiene las suyas?
