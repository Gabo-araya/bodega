# Iteración 0 — PRD y esqueleto del proyecto

| | |
|---|---|
| **Estado** | En curso desde el 2026-12-05 |
| **Decisiones** | D-001 a D-010 |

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

Se presentaron ocho preguntas (sección 11 del PRD, en su versión borrador), cada una con opciones y una recomendación. El usuario **aceptó todas las recomendaciones** y precisó que el sistema corre solo en su equipo personal (D-007) y que necesita saber qué le falta comprar (D-009). Detalle en [DECISIONES.md](DECISIONES.md).

## Diseño

- **Servicios:** `db` (PostgreSQL 17) y `web` (Django + Gunicorn), sin `worker` (D-010). Puertos solo en `127.0.0.1` (D-007).
- **Apps:** solo `core` en esta iteración. `inventario`, `compras`, `proyectos` y `archivos` llegan con sus iteraciones.
- **Menú:** Inicio · Inventario · Proyectos · Pedidos · Admin. Las secciones que no existen todavía responden con una página provisional definida en `core/menu.py`.
- **Lo que no cambia:** la metodología se aplica tal cual, salvo lo que D-007 deja fuera (HTTPS, proxy, HSTS, `PRODUCCION.md`).

## Plan por pasos

| Paso | Contenido | Estado |
|---|---|---|
| 1 | PRD, decisiones, historial y este documento | Hecho |
| 2 | `requirements*.txt`, `pyproject.toml`, `.gitignore`, `.dockerignore`, `.env.example`, `Dockerfile`, `compose.yaml` | Hecho |
| 3 | Proyecto Django `core`: `settings.py` seguro, `ModeloBase`, login propio, `/salud/`, páginas de error, `base.html` con menú, tema claro/oscuro | Pendiente |
| 4 | Bootstrap, Bootstrap Icons y HTMX en `static/vendor/`, verificados por SHA-512, con `VERSIONES.md` | Pendiente |
| 5 | Tests de las reglas del proyecto (metodología §10) y revisión en navegador con axe-core | Pendiente |
| 6 | `README.md`, `ARQUITECTURA.md`, `DESARROLLO.md`, `OPERACION.md` (arranque, respaldo y restauración) | Pendiente |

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

## Propuesta para la iteración siguiente

Iteración 1: catálogo e inventario (categorías, componentes, especificaciones, ubicaciones, existencias; lista con búsqueda y ficha), según la sección 12 del PRD.
