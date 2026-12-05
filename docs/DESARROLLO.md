# Desarrollo

Cómo instalar Bodega desde cero, trabajar en el día a día y agregar una pantalla. La forma de trabajar está en la [metodología](metodologia.md).

## Requisitos del equipo

| Qué | Versión | Comprobar |
|---|---|---|
| Ubuntu | 24.04 | `lsb_release -d` |
| Python del sistema | 3.12 | `/usr/bin/python3.12 --version` |
| Docker con Compose v2 | 29 / 2.40 o más | `docker compose version` |

## Primera instalación

```bash
# 1. Entorno de Python para tests y herramientas (el mismo Python que la imagen de Docker)
/usr/bin/python3.12 -m venv venv
venv/bin/pip install -r requirements-dev.txt
venv/bin/playwright install chromium       # Solo para la revisión en navegador (~125 MB)

# 2. Configuración: completar los cambiar-...
cp .env.example .env && chmod 600 .env
python3 -c 'import secrets; print(secrets.token_urlsafe(50))'   # para DJANGO_SECRET_KEY

# 3. Carpetas de datos (si no, Docker las crea a nombre de root)
mkdir -p data/postgres data/media

# 4. Levantar, migrar y crear un usuario
docker compose up -d --build
docker compose exec web python manage.py migrate
docker compose exec web python manage.py createsuperuser
```

En `.env` hay que revisar:

| Variable | Para qué |
|---|---|
| `DJANGO_ALLOWED_HOSTS` | Las IP o nombres con que se entra. Hoy `localhost,127.0.0.1,192.168.1.4` |
| `APP_IP_WEB` | `0.0.0.0` para verla desde la red de la casa; `127.0.0.1` para solo este equipo |
| `APP_PUERTO_WEB`, `APP_PUERTO_DB` | 8001 y 5433, distintos de los de `vigia` |
| `DATABASE_URL` | Para el `venv`; su puerto debe ser `APP_PUERTO_DB` |
| `UID`, `GID` | Los de `id -u` e `id -g` |

## Trabajo diario

| Tarea | Comando |
|---|---|
| Levantar o reconstruir tras un cambio | `docker compose up -d --build` |
| Servidor con recarga automática (en el puerto 8003, para no chocar con `web`) | `DJANGO_DEBUG=True venv/bin/python manage.py runserver 127.0.0.1:8003` |
| Tests | `venv/bin/pytest` |
| Estilo | `venv/bin/ruff check .` y `venv/bin/ruff format .` |
| Revisión en navegador | `venv/bin/python test_files/revision_navegador.py` |
| Crear migraciones | `venv/bin/python manage.py makemigrations` |
| Aplicar migraciones a la base real | `docker compose exec web python manage.py migrate` |
| Logs | `docker compose logs -f web` |

- `runserver` usa la **base real** (la de `DATABASE_URL` en `.env`): sirve para mirar, no para probar cosas que borren datos.
- Las migraciones de la base real se aplican **solo dentro del contenedor**. Los tests usan su propia base (`test_bodega`), que crea y borra `pytest-django`.
- `docker compose down -v` no borra los datos (están en `data/`, no en volúmenes de Docker), pero no hace falta usarlo.

## Tests y revisión en navegador

- **`venv/bin/pytest`:** los tests de `test_files/`. Además del comportamiento, vigilan las reglas del proyecto: sesión obligatoria, CSP estricta, plantillas sin código en línea, todas las secciones del menú responden, auditoría sin contraseña, configuración que no arranca con una clave de ejemplo y huellas de las bibliotecas.
- **`venv/bin/python test_files/revision_navegador.py`:** recrea la base `bodega_pruebas` (se niega con cualquier otra), levanta Django en el puerto 8002 y recorre las páginas en Chromium en tema claro, tema oscuro y celular de 390 px, y además sin JavaScript. El criterio es **0 problemas**: violaciones de axe-core (WCAG 2.2 AA), errores de consola o de la CSP, recursos que fallan y desplazamiento horizontal. Las capturas quedan en `test_files/capturas/` y el reporte en `test_files/reportes/`.
- Si una página nueva debe revisarse, se agrega a `PAGINAS_CON_SESION` o `PAGINAS_SIN_SESION` del script.

**Criterio de cierre de un paso:** `pytest` en verde (anotar cuántos), `ruff check .` limpio y, si cambió la interfaz, la revisión en navegador sin problemas.

## Cómo agregar una pantalla

1. **App:** si es una sección nueva del menú, una app nueva (`venv/bin/python manage.py startapp <app>`), agregada a `INSTALLED_APPS`.
2. **Vista como función**, con `@require_GET` / `@require_POST`. Exige sesión sin hacer nada; si debe ser pública, `@login_not_required` y una fila en [DECISIONES.md](DECISIONES.md#vistas-públicas).
3. **Plantilla** que extiende `base.html`, con los bloques `titulo` y `contenido`. Sin `<script>`, `style=` ni `on…=` (un test lo revisa). Íconos con `aria-hidden="true"` y texto al lado. Tablas con `<caption>` y `<th scope>`.
4. **Formularios** que heredan de `core.formularios.EstiloBootstrap`, mostrados con `parciales/resumen_errores.html` y `parciales/campo.html`.
   **Texto en Markdown:** `{% load textos %}` y `{{ texto|markdown_seguro }}`, dentro de `<div class="contenido-markdown">`. Nunca `|safe` sobre texto del usuario.
   **Listas:** seguir el patrón de `inventario` (ver [ARQUITECTURA.md](ARQUITECTURA.md#patrón-de-listas)): `core/listas.py`, `render_htmx` y `parciales/paginacion.html`.
5. **Menú:** en `core/menu.py`, quitar `iteracion` de la sección. Su ruta provisional desaparece sola, y la app debe definir una ruta con el nombre que indica `ruta` (por ejemplo, `inventario`).
6. **Modelos** que heredan de `core.models.ModeloBase`, registrados en el admin y en `AUDITLOG_INCLUDE_TRACKING_MODELS`.
7. **Tests** en `test_files/test_iteracion_N_<tema>.py` y, si cambió la interfaz, la página en `revision_navegador.py`.

La lista completa está en la [metodología §13](metodologia.md#13-listas-de-comprobación).

## Actualizar dependencias

- **Python:** cambiar la versión en `requirements*.txt` (con su comentario), `venv/bin/pip install -r requirements-dev.txt`, correr los tests y reconstruir la imagen. Django se mantiene en la LTS (5.2 hasta abril de 2028; la siguiente LTS es la 6.2).
- **Front-end y axe-core:** ver [static/vendor/VERSIONES.md](../static/vendor/VERSIONES.md#cómo-actualizar).

## Si el `venv` se rompe

Por ejemplo, después de una actualización de Ubuntu que cambie Python:

```bash
rm -rf venv
/usr/bin/python3.12 -m venv venv
venv/bin/pip install -r requirements-dev.txt
```
