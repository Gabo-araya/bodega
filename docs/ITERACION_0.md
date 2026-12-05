# Iteración 0 — PRD y esqueleto del proyecto

| | |
|---|---|
| **Estado** | En curso desde el 2026-12-05 |
| **Decisiones** | D-001 a D-006, D-008 a D-012 |

## Objetivo

Definir el producto y dejar funcionando el esqueleto que exige la [metodología](metodologia.md): Docker, configuración segura, login, menú, `/salud/`, páginas de error, front-end local verificado, tests de las reglas del proyecto y documentación base. Todavía no hay funciones de inventario.

## Pedido y evaluación

| N° | Pedido | Qué había | Dificultad |
|---|---|---|---|
| P1 | Un sistema para inventariar componentes de electrónica y microcontroladores, con su origen (tienda, precio, fecha de compra) | Nada: carpeta vacía con `docs/metodologia.md` | — |
| P2 | Proyectos DIY sin fecha de término, con objetivos, tareas y componentes, para saber qué se puede hacer con lo que se tiene | Nada | — |
| P3 | Descripción de los componentes con explicación, diagramas, imágenes y manuales | Nada | — |
| P4 | Registro de errores y aciertos para escribir artículos de un blog más adelante | Nada | — |
| P5 | Saber qué falta comprar; corre solo en el equipo de la casa | Nada | — |

## Decisiones del usuario

Se presentaron ocho preguntas (sección 11 del PRD, en su versión borrador), cada una con opciones y una recomendación. El usuario **aceptó todas las recomendaciones** y precisó que el sistema corre solo en su equipo personal (D-007) y que necesita saber qué le falta comprar (D-009). Durante el paso 3 agregó que habrá un solo usuario, `admin` (D-011), y que necesita verlo desde su notebook en la red de la casa: D-012 reemplaza a D-007. Detalle en [DECISIONES.md](DECISIONES.md).

## Diseño

- **Servicios:** `db` (PostgreSQL 17) y `web` (Django + Gunicorn), sin `worker` (D-010). La web se ve desde la red de la casa; la base de datos, solo desde el M720q (D-012).
- **Apps:** solo `core` en esta iteración. `inventario`, `compras`, `proyectos` y `archivos` llegan con sus iteraciones.
- **Menú:** Inicio · Inventario · Proyectos · Pedidos · Admin. Las secciones que no existen todavía responden con una página provisional definida en `core/menu.py`.
- **Lo que no cambia:** la metodología se aplica tal cual, salvo lo que D-012 deja fuera (HTTPS, proxy, HSTS, `PRODUCCION.md`) y lo que D-011 hace innecesario (`core/permisos.py`).

## Plan por pasos

| Paso | Contenido | Estado |
|---|---|---|
| 1 | PRD, decisiones, historial y este documento | Hecho |
| 2 | `requirements*.txt`, `pyproject.toml`, `.gitignore`, `.dockerignore`, `.env.example`, `Dockerfile`, `compose.yaml` | Hecho |
| 3 | Proyecto Django `core`: `settings.py` seguro, `ModeloBase`, login propio, `/salud/`, páginas de error, `base.html` con menú, tema claro/oscuro. **Incluye** el front-end en `static/vendor/`, que las plantillas necesitan para funcionar, y los tests de las reglas del proyecto | Hecho |
| 4 | Revisión en navegador con Playwright y axe-core (tema claro, oscuro y celular) | Hecho |
| 5 | `README.md`, `ARQUITECTURA.md`, `DESARROLLO.md`, `OPERACION.md` (arranque, respaldo y restauración) | Pendiente |

## Resultado de cada paso

### Paso 1 — PRD y decisiones

- Archivos: `docs/PRD-bodega.md`, `docs/DECISIONES.md`, `docs/HISTORIAL.md`, `docs/ITERACION_0.md`.
- Tests: todavía no hay código.

### Paso 2 — Archivos base y Docker

- Archivos: `requirements.txt`, `requirements-dev.txt`, `pyproject.toml`, `.gitignore`, `.dockerignore`, `.env.example`, `Dockerfile`, `compose.yaml`.
- **Versiones** consultadas en PyPI el 2026-12-05. Django 5.2.20 (la LTS vigente; Django 6.1 no es LTS). Se fijan también las dependencias indirectas. Verificado en un `venv` limpio: lo instalado es idéntico a los `requirements` y `pip check` no encuentra conflictos.
- **Puertos y red propios:** en el equipo ya corre otro proyecto (`vigia`) con los puertos 8000 y 5432 y la red `172.30.0.0/24`. Bodega usa **8001** (web), **5433** (base de datos) y **`172.31.0.0/24`**, todo configurable en `.env`. La aplicación queda en `http://127.0.0.1:8001/`.
- `.env` creado con clave de Django y contraseña de PostgreSQL aleatorias, permisos `600`.
- `docs/` excluido de `ruff`: la versión 0.17 también formatea los bloques de código de los Markdown, y los ejemplos de la metodología no son código del proyecto.
- Verificación: `docker compose config` válido; el contenedor `db` arranca sano (`healthy`) y escucha solo en `127.0.0.1:5433`; `ruff check .` limpio. La imagen `web` se construye en el paso 3, cuando exista el proyecto Django (la necesita `collectstatic`).
- Tests: todavía no hay.

### Paso 3 — Proyecto Django, front-end y tests

- **Proyecto:** `manage.py`; en `core/`: `settings.py`, `urls.py`, `wsgi.py`, `views.py` (inicio, sección provisional, `/salud/`, redirección del login del admin), `menu.py`, `context_processors.py`, `models.py` (`ModeloBase`) y `formularios.py` (clases de Bootstrap y errores ligados al campo con `aria-describedby`).
- **Plantillas:** `base_comun.html` (el `<head>`, compartido para no duplicarlo), `base.html` (menú), `base_simple.html` (login y errores), `entrar.html`, `bloqueado.html` (axes), `400`, `403`, `403_csrf`, `404`, `500`, `core/inicio.html`, `core/provisional.html` y los parciales `campo`, `resumen_errores` y `mensajes`.
- **Menú sin JavaScript:** no usa el menú colapsable de Bootstrap, que lo necesita; las secciones se acomodan en dos líneas en un celular. El botón de tema aparece solo si hay JavaScript. `tema.js` se carga sin `defer` para aplicar el tema antes de pintar la página.
- **Front-end:** Bootstrap 5.3.9, Bootstrap Icons 1.13.2 y HTMX 2.0.11, descargados con `test_files/descargar_vendor.py`, verificados contra el SHA-512 de npm y con la huella SHA-256 de cada archivo en `static/vendor/VERSIONES.md`. Se incluyen los `.map` de Bootstrap porque el almacenamiento con manifiesto falla si una referencia no existe.
- **Sin `core/proxy.py`** ni `DJANGO_PROXIES`: no hay proxy delante (D-012). Axes usa `REMOTE_ADDR`.
- **`check --deploy`:** sin avisos; cuatro silenciados a propósito (HTTPS, cookies seguras, HSTS), documentados en `settings.py` y en D-012.
- **D-012 aplicado:** `APP_IP_WEB=0.0.0.0` en `.env`, `DJANGO_ALLOWED_HOSTS` con `192.168.1.4`. Verificado: `http://192.168.1.4:8001/` responde; un `Host` desconocido recibe 400; el puerto 5433 no responde desde la IP de la red.
- **Docker:** la imagen se construye, `migrate` corre dentro del contenedor, `web` queda sano (`healthy`) y los estáticos se sirven con hash en el nombre.
- **Tests:** `test_files/conftest.py` y `test_files/test_iteracion_0_base.py`: sesión obligatoria, `/salud/` pública, todas las secciones del menú responden, `aria-current`, login y errores accesibles, logout solo por POST, login del admin con `next` validado, bloqueo tras 5 intentos, contraseña de 12 caracteres, CSP estricta, cabeceras, plantillas sin código en línea, 404 en español, 500 sin contexto, auditoría sin contraseña, arranque rechazado con clave de ejemplo o corta, y huellas de `static/vendor/`. **47 tests pasan**; `ruff check .` limpio.

### Paso 4 — Revisión en navegador

- **Archivos:** `test_files/revision_navegador.py`, `test_files/ajustes_revision.py` (base `bodega_pruebas` y estáticos sin manifiesto), `test_files/vendor/` con axe-core 4.14.1 y su `VERSIONES.md`, y `static/img/favicon.svg`. `descargar_vendor.py` ahora también baja axe-core, a `test_files/vendor/`, que nunca se sirve. Playwright 1.65.3 queda en `requirements-dev.txt`.
- **Qué revisa:** recrea `bodega_pruebas` (se niega con cualquier otro nombre), levanta Django con `DEBUG=False` en el puerto 8002 y recorre en Chromium 9 páginas en tema claro, tema oscuro y celular de 390 px. Las páginas son: login, login con error, bloqueo de axes, inicio, las tres secciones, y 404 con sesión y sin ella. En cada una revisa axe-core (WCAG 2.2 A/AA y buenas prácticas), errores de consola y de la CSP, recursos que fallan y desplazamiento horizontal. Además revisa que el primer Tab llegue a "Saltar al contenido" y que el botón de tema recorra claro → oscuro → automático y se conserve al recargar. Sin JavaScript revisa que se pueda entrar, navegar el menú y salir, y que el botón de tema no aparezca.
- **Problemas que encontró y se corrigieron:**
  - Contraste bajo 4,5:1 en los enlaces del menú (tema claro) y en los botones "Tema" y "Salir" (ambos temas): los colores por defecto de Bootstrap 5.3 sobre `bg-body-tertiary`. Se usan las variantes `*-text-emphasis` en `bodega.css`.
  - "Saltar al contenido" empujaba el encabezado al recibir el foco, y el clic siguiente caía en otro lugar. Ahora flota encima.
  - El navegador pedía `/favicon.ico` y recibía 404: se agregó un ícono.
- **Resultado:** 27 páginas revisadas con axe, **0 violaciones**, consola limpia y sin desplazamiento horizontal. Las capturas, revisadas a mano en los tres modos, quedan en `test_files/capturas/` (no versionadas).
- **Tests:** 48 pasan (el test de huellas ahora cubre también `test_files/vendor/`); `ruff check .` limpio.

## Propuesta para la iteración siguiente

Iteración 1: catálogo e inventario (categorías, componentes, especificaciones, ubicaciones, existencias; lista con búsqueda y ficha), según la sección 12 del PRD.
