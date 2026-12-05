# Metodología de trabajo — Plantilla para proyectos Django

Cómo construir y mantener una aplicación web con **Docker + Django + PostgreSQL + HTMX + Bootstrap**: el stack tecnológico, el ciclo de trabajo y las buenas prácticas de código, seguridad, accesibilidad, pruebas y documentación.

Es una plantilla: donde dice `<proyecto>` va el nombre del proyecto, y `<app>` el de una app de Django.

---

## 1. Principios

| Principio | Qué significa en la práctica |
|---|---|
| **Seguro por defecto** | Toda vista exige sesión, la CSP no permite código en línea, `DEBUG` vale `False` si nadie lo define y la aplicación no arranca con una clave de ejemplo. Lo inseguro se pide a propósito, nunca queda por olvido |
| **Simple antes que astuto** | Menos piezas que operar. PostgreSQL hace de cola antes de sumar Celery o Redis; `pip` con versiones fijas antes de otra herramienta; HTMX antes que una SPA |
| **Admin primero** | Lo de uso esporádico vive en el admin de Django. Las pantallas a medida (HTMX) se reservan para el trabajo diario |
| **Una sola implementación por responsabilidad** | Un menú, un patrón de listas, una exportación, un validador por tipo de dato, una plantilla por reporte. Nada duplicado |
| **Accesible por diseño** | WCAG 2.2 AA, verificado con axe-core en un navegador real, no solo declarado |
| **Decidir con el usuario** | Las decisiones de diseño las toma el usuario (el dueño del producto), con opciones y una recomendación. Cada una queda registrada con su motivo |
| **Documentar mientras se programa** | Un cambio importante no está terminado hasta que su documentación está al día |

---

## 2. Stack tecnológico

### 2.1 Base

| Capa | Tecnología | Por qué |
|---|---|---|
| Lenguaje | **Python** del sistema operativo (hoy 3.12) | La misma versión en el `venv` local y en la imagen de Docker: mismo comportamiento en ambos lados. Se actualiza con el sistema y no se rompe |
| Framework web | **Django LTS** (hoy 5.2) | Admin, autenticación, ORM, migraciones y CSRF incluidos. Se migra de LTS a LTS |
| Base de datos | **PostgreSQL** (hoy 17) | Robusta, con JSON y bloqueos de fila para usarla como cola (`select_for_update(skip_locked=True)`) |
| Interactividad | **HTMX 2** + `django-htmx` | Pantallas dinámicas sin SPA ni build de JavaScript |
| Estilos e íconos | **Bootstrap 5** + **Bootstrap Icons** | Componentes accesibles y tema oscuro incluidos |
| JavaScript propio | **Vanilla JS** en `static/js/` | Solo donde HTMX no alcanza |
| Servidor de aplicación | **Gunicorn** + **WhiteNoise** | Simple y probado; estáticos comprimidos y con hash en el nombre |
| Trabajo en segundo plano | Un **comando de Django** que corre siempre, en su propio contenedor | Con poco volumen no hace falta un sistema de colas: la base de datos es la cola |
| Contenedores | **Docker** + **Docker Compose v2** (no Podman ni `docker-compose` v1), con volúmenes físicos (bind mounts) en `data/` | Mismo entorno en desarrollo y producción; los datos sobreviven a los contenedores |

### 2.2 Bibliotecas de Python recomendadas

| Para qué | Bibliotecas |
|---|---|
| Configuración | `django-environ` (variables desde `.env`) |
| Seguridad | `django-axes` (fuerza bruta), `django-csp` (Content Security Policy), `django-auditlog` (auditoría) |
| Base de datos | `psycopg[binary]` |
| Interactividad | `django-htmx` |
| Según el proyecto | `httpx` (HTTP saliente), `openpyxl` (Excel), `WeasyPrint` (PDF accesible), `markdown` (contenidos en Markdown) |

### 2.3 Desarrollo y calidad

| Herramienta | Uso |
|---|---|
| `pytest` + `pytest-django` | Tests, en `test_files/` |
| `ruff` | Lint (`E`, `F`, `I`, `B` y `S` de seguridad) y formato; línea de 100 y comillas simples (el estilo del código que genera Django) |
| Playwright + axe-core | Revisión en navegador: accesibilidad, CSP, consola, tema oscuro y celular |

### 2.4 Reglas de las dependencias

- **Versiones fijas (`==`)** en `requirements.txt` (producción) y `requirements-dev.txt` (desarrollo, que empieza con `-r requirements.txt`). Cada línea lleva un comentario con su propósito.
- **Front-end sin CDN:** HTMX, Bootstrap y Bootstrap Icons se sirven desde `static/vendor/`, descargados del registro de npm y **verificados por SHA-512** contra `dist.integrity`. Una tabla en `static/vendor/VERSIONES.md` guarda versión, archivos, licencia, huella y el procedimiento para actualizar.
- Antes de sumar una dependencia: ¿lo resuelven Django, el ORM o la biblioteca estándar?

---

## 3. Estructura del proyecto

```
<proyecto>/
├── core/                 Proyecto Django y piezas comunes
│   ├── settings.py       Toda la configuración; los secretos salen de .env
│   ├── urls.py           Rutas base: /, /entrar/, /salir/, /admin/, /salud/
│   ├── menu.py           Única definición del menú
│   ├── context_processors.py
│   ├── models.py         ModeloBase (creado, modificado) y campos comunes
│   ├── htmx.py           render_htmx: página completa o fragmento
│   ├── listas.py         Búsqueda, filtros y paginación comunes
│   ├── pestanas.py       Pestañas de una ficha como páginas propias
│   ├── permisos.py       Decoradores de permisos por tipo de usuario
│   ├── exportacion.py    Excel y CSV seguros
│   ├── proxy.py          IP real detrás del proxy
│   └── views.py          Inicio, login, salud
├── <app>/                Una app de Django por sección del menú
├── templates/
│   ├── base.html         Layout con menú
│   ├── base_simple.html  Páginas sin menú: login y errores
│   ├── parciales/        Trozos reutilizables: campo, errores, paginación, pestañas
│   ├── <app>/            Plantillas de la app, con su carpeta parciales/ (HTMX)
│   └── 400/403/404/500   Páginas de error, sin detalles internos
├── static/
│   ├── css/<proyecto>.css
│   ├── js/               JavaScript propio (tema, utilidades)
│   └── vendor/           HTMX, Bootstrap, Bootstrap Icons y VERSIONES.md
├── test_files/           Tests (pytest), scripts de verificación y revisión en navegador
├── docs/                 Documentación en Markdown
├── data/                 Datos persistentes (no versionado): postgres/, media/…
├── Dockerfile
├── compose.yaml
├── .env.example          Plantilla de configuración (sí se versiona)
├── .env                  Configuración real con secretos (NO se versiona)
├── requirements.txt
├── requirements-dev.txt
└── pyproject.toml        Configuración de pytest y ruff
```

Reglas:

- **Una app de Django por sección del menú**, más `core/` para lo común.
- **La lógica pesada o que habla con el exterior va en Python puro**, sin Django, recibiendo su configuración desde un solo lugar de `core/`. Así se prueba sola y se puede aislar después.
- **El contenedor `web` nunca hace trabajo largo:** deja un pedido en la base de datos y un contenedor `worker` lo ejecuta.
- **Acceso a los datos solo con el ORM.**
- **Lo normal es desactivar, no borrar:** campos `activo` o `estado`, y `PROTECT` en las relaciones con historial. El borrado definitivo es una acción explícita del administrador.
- **Lo que se puede calcular no se guarda**, salvo que medir demuestre que hace falta.

---

## 4. Ciclo de trabajo

### 4.1 Iteraciones

El trabajo avanza en **iteraciones numeradas**. Cada una tiene su documento `docs/ITERACION_N.md` y una fila en `docs/HISTORIAL.md` (iteración, fechas, qué se hizo, enlace).

```mermaid
flowchart LR
    A["Pedido<br/>del usuario"] --> B["Evaluación<br/>qué hay · dificultad"]
    B --> C["Opciones con<br/>recomendación"]
    C --> D["Decisión<br/>del usuario"]
    D --> E["Registro en<br/>DECISIONES.md"]
    E --> F["Plan<br/>por pasos"]
    F --> G["Paso: código,<br/>tests y docs"]
    G --> H["Commit<br/>(lo hace el usuario)"]
    H --> G
    G --> I["Cierre de<br/>la iteración"]
```

Estructura de `ITERACION_N.md`:

1. **Encabezado:** estado (en curso o cerrada, con fechas) y las decisiones que toma.
2. **Objetivo** en una o dos frases.
3. **Pedido y evaluación:** una tabla con cada pedido (P1, P2…), **qué había** antes y su dificultad.
4. **Decisiones del usuario:** qué opciones se presentaron y cuál eligió.
5. **Diseño:** modelos, permisos, pantallas, seguridad y **lo que no cambia**.
6. **Plan por pasos** y **resultado de cada paso:** archivos tocados, tests nuevos y cuántos tests pasan.
7. **Propuesta para la iteración siguiente** e ideas descartadas.

**Un documento de iteración cerrada no se reescribe:** los cambios posteriores van en la iteración que los hace.

### 4.2 Decisiones

- **Las decisiones de diseño las toma el usuario.** Se presentan opciones concretas, con ventajas, riesgos y una recomendación.
- Cada decisión vigente va en `docs/DECISIONES.md`, en una tabla: **número (D-NNN), fecha, decisión, motivo y consecuencias**. Ante una diferencia con el PRD, manda el registro.
- **Los números no se reutilizan:** una decisión que reemplaza a otra lo dice ("Reemplaza a D-017"); las descartadas se quitan y queda el salto.
- El código cita la decisión en comentarios y docstrings (`# D-042: …`), para que el porqué esté a un clic.
- También se registran los **riesgos aceptados**, con su mitigación y cuándo reevaluarlos.

### 4.3 Git

- **El asistente no ejecuta comandos de git ni hace commits.** Los hace el usuario; el asistente sugiere un mensaje simple.
- Un commit por paso: `Iteración N, paso M: <qué se hizo>`.
- `.gitignore`: `.env*` (salvo `.env.example`), `data/`, respaldos, `staticfiles/`, `media/`, cachés y capturas de las revisiones.
- `.dockerignore`: lo mismo, más `.git/`, `docs/` y `test_files/`. Ni secretos ni datos dentro de una imagen.

---

## 5. Código

### 5.1 Vistas

- **Siempre funciones, nunca clases** (nada de `View`, `TemplateView`, `ListView`…). Única excepción: login y logout con `LoginView` y `LogoutView` de Django, que ya validan `next` y protegen el logout contra CSRF. Las clases sí se usan fuera de las vistas: modelos, formularios, admin y `dataclass`.
- **Método HTTP restringido** con `@require_GET`, `@require_POST` o `@require_http_methods`. Lo que cambia datos es POST; una descarga es GET.
- **Todo exige sesión** con `LoginRequiredMiddleware`. Una vista pública se marca con `@login_not_required` y se justifica en `DECISIONES.md`.
- **Los permisos se revisan en el servidor**, no solo escondiendo el botón:

```python
# core/permisos.py
from functools import wraps
from django.core.exceptions import PermissionDenied


def solo_administrador(vista):
    """Responde 403 a quien no entra al admin."""

    @wraps(vista)
    def envoltura(request, *args, **kwargs):
        if not request.user.is_staff:
            raise PermissionDenied
        return vista(request, *args, **kwargs)

    return envoltura
```

- **Redirecciones seguras:** un `?volver=` o `next` se valida con `url_has_allowed_host_and_scheme` (sin open redirect).

### 5.2 Modelos

- Todo modelo hereda de un **`ModeloBase` abstracto** con `creado` (`auto_now_add`) y `modificado` (`auto_now`).
- Los campos que se repiten con el mismo comportamiento se definen una vez en `core/models.py` (por ejemplo, un `URLField` que completa `https://`).
- **Configuraciones editables de una sola fila**, con un método de clase `actual()` y la fila creada por una migración de datos.
- **Managers con consultas con nombre** (`Modelo.objects.visibles()`) en vez de repetir filtros en las vistas.
- Estados con `TextChoices`, con el texto visible en español.
- Cada modelo se registra en el admin y en `AUDITLOG_INCLUDE_TRACKING_MODELS`, **excluyendo** los campos sensibles o ruidosos (contraseña, último acceso, JSON grandes, latidos).
- **Las migraciones las genera Django** y no se editan a mano.
- **Cambios de estado con el estado deseado** (`activo=si`/`no`), no "invertir": un doble clic no deshace la acción.
- Trabajo concurrente sobre una cola con `select_for_update(skip_locked=True)`.

### 5.3 Piezas comunes

| Necesidad | Una sola implementación |
|---|---|
| Menú (y rutas provisionales de las secciones pendientes) | `core/menu.py`: una `dataclass` por sección, entregada a las plantillas por un context processor |
| Página completa o fragmento HTMX | `core/htmx.py:render_htmx` |
| Búsqueda, filtros y paginación | `core/listas.py` |
| Pestañas de una ficha | `core/pestanas.py` + `templates/parciales/pestanas.html` |
| Exportar a Excel y CSV | `core/exportacion.py` |
| Permisos | `core/permisos.py` |
| IP real detrás del proxy | `core/proxy.py` |
| Campos y errores de formulario | `templates/parciales/campo.html` y `resumen_errores.html` |

```python
# core/htmx.py
from django.shortcuts import render
from django.utils.cache import patch_vary_headers


def es_parcial(request):
    """HTMX pide un fragmento, salvo al restaurar el historial (botón Atrás)."""
    return bool(request.htmx) and not request.htmx.history_restore_request


def render_htmx(request, plantilla, plantilla_parcial, contexto):
    parcial = es_parcial(request)
    respuesta = render(
        request, plantilla_parcial if parcial else plantilla, {**contexto, 'es_parcial': parcial}
    )
    # La misma URL entrega HTML distinto según HX-Request: que el caché no los mezcle.
    patch_vary_headers(respuesta, ['HX-Request'])
    return respuesta
```

Una lista y su exportación comparten la **misma función de filtrado**: el archivo trae exactamente lo que muestra la pantalla.

### 5.4 Estilo

- **Nombres en español** (funciones, variables, modelos, rutas), sin tildes en los identificadores (`configuracion`, `pestanas`).
- La entrada siempre acotada: los filtros solo aceptan opciones conocidas (si no, el valor por defecto) y los textos tienen un largo máximo.
- Constantes con nombre al inicio del módulo (`POR_PAGINA`, `FILTROS_ESTADO`), con un comentario.
- Comentarios y docstrings que explican **por qué**, y citan la decisión.
- **Código simple y legible** por sobre código "astuto".

---

## 6. Interfaz

- **Idioma:** todas las pantallas, mensajes, reportes y páginas de error en el idioma del usuario (por defecto, **español de Chile**). `LANGUAGE_CODE` y `TIME_ZONE` acordes (`'es'`, `'America/Santiago'`).
- **Mejora progresiva:** todo funciona sin JavaScript. HTMX solo acelera.
- **Patrón de listas:** los filtros y la página viajan en la URL (`?q=…&estado=…&pagina=…`), así una búsqueda se comparte y el botón Atrás funciona. Con HTMX se pide solo el fragmento de resultados (`templates/<app>/parciales/`), la URL se actualiza (`hx-push-url`) y el total se anuncia en una región `role="status"`.
- **Pestañas como páginas propias**, cada una con su URL, sin JavaScript.
- **HTMX seguro y compatible con la CSP**, en `base.html`:

```html
<meta name="htmx-config" content='{"allowEval": false, "allowScriptTags": false, "includeIndicatorStyles": false, "selfRequestsOnly": true}'>
...
<body hx-headers='{"X-CSRFToken": "{{ csrf_token }}"}'>
```

- **Sin estilos ni scripts en línea:** nada de `<script>` en la plantilla, `style="…"` ni `onclick`. Los estilos van en `static/css/` y el JavaScript en `static/js/`, cargado con `defer`.
- **Plantillas:** `base.html` o `base_simple.html`, con los bloques `titulo` y `contenido`.
- **Mensajes de Django** con las clases de Bootstrap (`MESSAGE_TAGS = {messages.ERROR: 'danger'}`).
- **Vínculos externos** con `target="_blank" rel="noopener noreferrer"`, solo para `http://` o `https://`.
- **Tema claro, oscuro o automático** con `data-bs-theme` de Bootstrap, aplicado desde un archivo JavaScript (no en línea).

---

## 7. Accesibilidad (WCAG 2.2 AA)

- Íconos siempre con `aria-hidden="true"` y un texto visible o `visually-hidden` al lado.
- Estados, severidades y contadores **siempre con texto**, nunca solo con color.
- Tablas con `<caption>` y `<th scope>`; si un gráfico es importante, también como tabla.
- Enlace "Saltar al contenido principal", `<html lang>`, `aria-current="page"` en el menú y `nav` con `aria-label`.
- Foco gestionado después de cada intercambio HTMX y `aria-live="polite"` donde el cambio debe anunciarse.
- Formularios con `<label>` asociado, errores junto al campo y un resumen de errores al inicio.
- Contraste revisado en tema claro y oscuro; sin desplazamiento horizontal a 390 px.
- Documentos generados (PDF) etiquetados y accesibles (PDF/UA), desde la misma plantilla que la pantalla.
- **Verificación en un navegador real** con Playwright y axe-core: **0 violaciones** es el criterio de cierre.

---

## 8. Seguridad

### 8.1 Configuración de Django

```python
# core/settings.py (extracto)
env = environ.Env()
environ.Env.read_env(BASE_DIR / '.env')

SECRET_KEY = env.str('DJANGO_SECRET_KEY')                  # Obligatoria: sin ella no arranca
DEBUG = env.bool('DJANGO_DEBUG', default=False)            # Modo seguro si se olvida
if not DEBUG and (SECRET_KEY.startswith('cambiar') or len(SECRET_KEY) < 50):
    raise ImproperlyConfigured('DJANGO_SECRET_KEY es de ejemplo o demasiado corta.')

SESSION_COOKIE_AGE = 60 * 60 * 8                           # Una jornada, no dos semanas
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = True                                # Con HTMX el token va en hx-headers
X_FRAME_OPTIONS = 'DENY'
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = 'same-origin'
SECURE_CROSS_ORIGIN_OPENER_POLICY = 'same-origin'

CONTENT_SECURITY_POLICY = {'DIRECTIVES': {
    'default-src': [SELF], 'script-src': [SELF], 'style-src': [SELF],
    'img-src': [SELF, 'data:'], 'font-src': [SELF], 'connect-src': [SELF],
    'form-action': [SELF], 'frame-ancestors': [NONE], 'base-uri': [NONE], 'object-src': [NONE],
}}

if env.bool('DJANGO_HTTPS', default=False):                # Detrás del proxy con HTTPS
    SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = True
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SECURE_HSTS_SECONDS = env.int('DJANGO_HSTS_SEGUNDOS', default=0)  # 1 día al inicio
```

### 8.2 Medidas de la aplicación

| Medida | Cómo |
|---|---|
| Secretos solo en `.env` (permisos `600`) | Plantilla versionada en `.env.example` con valores `cambiar-...` |
| Sesión obligatoria por defecto | `LoginRequiredMiddleware`; excepciones con `@login_not_required` |
| Contraseñas de 12 caracteres como mínimo | `MinimumLengthValidator` y los demás validadores de Django |
| Fuerza bruta | `django-axes`: 5 intentos bloquean la combinación usuario + IP por 1 hora (bloquear solo el usuario permitiría dejar bloqueada una cuenta ajena) |
| IP real | Middleware propio: `X-Forwarded-For` solo cuenta lo que agregan los N proxies de confianza (`DJANGO_PROXIES`) |
| CSP estricta | Sin `unsafe-inline` ni `unsafe-eval`; un test revisa que ninguna plantilla tenga código en línea |
| HSTS | Sin `includeSubDomains` ni `preload` si el dominio padre tiene otros sitios |
| Una sola puerta de entrada | `/admin/login/` redirige al login propio, conservando `next`; logout solo por POST |
| Auditoría | `django-auditlog` siempre activo y de solo lectura en el admin |
| **Todo contenido externo es hostil** | Se escapa al mostrarlo (sin `|safe` sobre datos externos); las exportaciones neutralizan las celdas que empiezan con `=`, `+`, `-`, `@` |
| Descargas | `Cache-Control: no-store`; el nombre del archivo lo arma el código, nunca el usuario |
| Carga de archivos | Tamaño y filas máximos; la confirmación vuelve a validar todo sin confiar en la vista previa |
| Health check (`/salud/`) | Público, sin detalles internos si algo falla |
| Errores | Páginas 400/403/404/500 propias, sin trazas |
| `check --deploy` | Sin avisos, salvo los silenciados a propósito y documentados |

### 8.3 Peticiones salientes

Si la aplicación descarga URL que escribe un usuario:

- **Una sola salida** a internet en el código, con protección **SSRF**: resolver una vez, validar todas las IP (sin loopback, link-local ni metadata, ni la red interna de Docker) y conectarse a la IP validada; seguir las redirecciones a mano y validarlas igual.
- Límites de tamaño (contado ya descomprimido), de tiempo total y de redirecciones; TLS siempre verificado; expresiones regulares con tiempo máximo (paquete `regex`) contra ReDoS.
- User-Agent propio, que identifique al sistema.

### 8.4 Contenedores

- Usuario sin privilegios con el UID/GID del equipo (`ARG UID=1000`), para que los archivos de `data/` no queden a nombre de root.
- `read_only: true` con `tmpfs: /tmp`, `cap_drop: [ALL]` y `security_opt: [no-new-privileges:true]`.
- El contenedor que procesa trabajo pesado o contenido externo, con `mem_limit`, `memswap_limit` (igual, sin swap) y `pids_limit`: si se excede, cae él y no la aplicación.
- **Puertos publicados solo en `127.0.0.1`**; el acceso externo pasa por un proxy con HTTPS (Caddy, nginx).
- Red interna con subred fija, declarada también en `.env`.
- `HEALTHCHECK` en la imagen; `depends_on` con `condition: service_healthy` para la base de datos.

### 8.5 Cadena de suministro

- Versiones fijas, front-end local verificado por hash y reglas de seguridad de `ruff` (`S`, bandit).
- Imágenes base oficiales y fijas en su versión mayor (`python:3.12-slim-<debian>`, `postgres:17-<debian>`), reconstruidas con `--pull` cada mes.

---

## 9. Docker

### 9.1 `Dockerfile`

```dockerfile
FROM python:3.12-slim-trixie
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1

ARG UID=1000
ARG GID=1000
RUN groupadd --gid "${GID}" app \
    && useradd --uid "${UID}" --gid app --no-create-home --shell /usr/sbin/nologin app

WORKDIR /app
# Primero solo las dependencias: Docker reutiliza esta capa mientras no cambien.
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY --chown=app:app . .

# Estáticos dentro de la imagen, con valores de entorno solo para este paso.
RUN DJANGO_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(50))')" \
    DATABASE_URL="sqlite:////tmp/build.sqlite3" \
    python manage.py collectstatic --noinput

USER app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/salud/', timeout=4)"]
CMD ["gunicorn", "core.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", \
     "--worker-tmp-dir", "/dev/shm", "--access-logfile", "-"]
```

### 9.2 `compose.yaml`

```yaml
name: <proyecto>

services:
  db:
    image: postgres:17-trixie
    restart: ${APP_RESTART:-no}
    environment:
      POSTGRES_DB: ${POSTGRES_DB:?Falta POSTGRES_DB en .env}
      POSTGRES_USER: ${POSTGRES_USER:?Falta POSTGRES_USER en .env}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:?Falta POSTGRES_PASSWORD en .env}
    volumes:
      - ${APP_DATA_DIR:-./data}/postgres:/var/lib/postgresql/data
    ports:
      - "127.0.0.1:5432:5432"           # Solo para el venv local, nunca desde la red
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U $${POSTGRES_USER} -d $${POSTGRES_DB}"]
      interval: 10s
    security_opt: [no-new-privileges:true]
    networks: [interna]

  web:
    build: { context: ., args: { UID: "${UID:-1000}", GID: "${GID:-1000}" } }
    image: <proyecto>-web:local
    restart: ${APP_RESTART:-no}
    env_file: .env
    environment:
      DATABASE_URL: postgres://${POSTGRES_USER}:${POSTGRES_PASSWORD}@db:5432/${POSTGRES_DB}
    depends_on: { db: { condition: service_healthy } }
    volumes:
      - ${APP_DATA_DIR:-./data}/media:/app/data/media
    ports:
      - "127.0.0.1:8000:8000"
    read_only: true
    tmpfs: [/tmp]
    cap_drop: [ALL]
    security_opt: [no-new-privileges:true]
    networks: [interna]

  worker:                                # Misma imagen, otro comando; sin puertos
    image: <proyecto>-web:local
    restart: ${APP_RESTART:-no}
    command: ["python", "manage.py", "worker"]
    env_file: .env
    environment:
      DATABASE_URL: postgres://${POSTGRES_USER}:${POSTGRES_PASSWORD}@db:5432/${POSTGRES_DB}
    depends_on: { db: { condition: service_healthy }, web: { condition: service_started } }
    mem_limit: 1g
    memswap_limit: 1g
    pids_limit: 64
    healthcheck: { disable: true }
    read_only: true
    tmpfs: [/tmp]
    cap_drop: [ALL]
    security_opt: [no-new-privileges:true]
    networks: [interna]

networks:
  interna:
    ipam:
      config:
        - subnet: ${APP_RED_INTERNA:-172.30.0.0/24}
```

### 9.3 El `worker`

- Un comando de Django (`manage.py worker`) con un ciclo que **nunca se detiene por un error**: lo registra y sigue.
- Toma los pedidos "en cola" de a uno con `select_for_update(skip_locked=True)`. Al arrancar, marca como fallidos los que quedaron "en curso".
- Deja un **latido** (como mucho una vez por minuto); la interfaz avisa si deja de latir.
- Cuando no hay pedidos, hace las **tareas programadas** (sincronizaciones, limpiezas, resúmenes), cada una con su hora en `settings.py` y recuperando la que se perdió si estaba detenido.
- Cada tarea programada también existe como comando de `manage.py`, para ejecutarla a mano. Las que borran tienen `--simular`.

---

## 10. Pruebas y calidad

- **Los tests viven en `test_files/` y no se borran**, junto con los scripts de verificación (`*.sh`) y las revisiones en navegador (`revision_*.py`).
- Se ejecutan con el **`venv` local** (el Python del sistema): `venv/bin/pytest`. Si se rompe, se recrea según `DESARROLLO.md`.
- `pyproject.toml`:

```toml
[tool.pytest.ini_options]
DJANGO_SETTINGS_MODULE = "core.settings"
testpaths = ["test_files"]
python_files = ["test_*.py"]

[tool.ruff]
line-length = 100
target-version = "py312"
extend-exclude = ["venv", "staticfiles", "data", "*/migrations"]

[tool.ruff.format]
quote-style = "single"

[tool.ruff.lint]
select = ["E", "F", "I", "B", "S"]

[tool.ruff.lint.per-file-ignores]
"test_files/*" = ["S101", "S105", "S106"]
```

- **`conftest.py`:** hash de contraseñas rápido (MD5, solo en tests) y almacenamiento de estáticos sin manifiesto.
- **Nombres:** `test_iteracion_N_<tema>.py` o por tema.
- **Sin internet:** lo que descarga algo se prueba contra un servidor HTTP local y fixtures reales en `test_files/fixtures/`.
- **Tests que vigilan las reglas del proyecto**, no solo el comportamiento:
  - CSP presente y estricta en las páginas.
  - Ninguna plantilla con `<script>` en línea, `style=` ni `on…=`.
  - Todas las secciones del menú responden.
  - Las vistas no públicas exigen sesión; las de administrador responden 403 al resto.
  - La auditoría no guarda la contraseña.
  - El 404 está en español y sin detalles.
- **Revisión en navegador** (Playwright + axe-core) en una **base de datos aparte** (`<proyecto>_pruebas`), en tema claro, oscuro y celular; el script se niega a correr contra la base real.
- **Criterio de cierre de un paso:** todos los tests pasan (anotar cuántos), `ruff check .` limpio y, si cambió la interfaz, la revisión en navegador sin violaciones.

---

## 11. Documentación

| Documento | Contenido |
|---|---|
| `README.md` | Qué hace, inicio rápido, comandos útiles y mapa de documentos |
| `docs/PRD-<proyecto>.md` | El producto: visión, principios, usuarios, requisitos con código (AUT-1, SEG-4…) y su estado |
| `docs/ARQUITECTURA.md` | Cómo está construido hoy: servicios, apps, modelo de datos, flujos, seguridad |
| `docs/DECISIONES.md` | Las decisiones vigentes, con fecha, motivo y consecuencias |
| `docs/DESARROLLO.md` | Requisitos del equipo, primera instalación, trabajo diario y cómo agregar una pantalla |
| `docs/PRODUCCION.md` | Servidor, proxy con HTTPS, respaldos, actualización, mantenimiento y monitoreo |
| `docs/HISTORIAL.md` + `docs/ITERACION_N.md` | Las iteraciones |
| `static/vendor/VERSIONES.md` | Bibliotecas front-end y sus huellas |

Reglas:

- Toda la documentación importante en **Markdown, en `docs/`**, con diagramas Mermaid y tablas.
- Se describe el sistema **tal como es**; la historia está en las iteraciones.
- **Se actualiza en el mismo paso** que cambia el código.
- **Nunca secretos**; ejemplos con dominios genéricos (`ejemplo.cl`).
- Si el proyecto tiene **ayuda para usuarios** dentro de la aplicación: escribirla desde el código (no desde la documentación), con los números de la configuración insertados como valores vivos y un test que falle si un estado o mensaje no está explicado.

---

## 12. Entornos y operación

### 12.1 Desarrollo

| Tarea | Comando |
|---|---|
| Primera vez | `/usr/bin/python3.12 -m venv venv && venv/bin/pip install -r requirements-dev.txt` |
| Configuración | `cp .env.example .env && chmod 600 .env` y completar los `cambiar-...` |
| Carpetas de datos | `mkdir -p data/postgres data/media` (si no, Docker las crea a nombre de root) |
| Levantar | `docker compose up -d --build` |
| Migraciones y administrador | `docker compose exec web python manage.py migrate` y `createsuperuser` |
| Tests y estilo | `venv/bin/pytest`, `venv/bin/ruff check .`, `venv/bin/ruff format .` |
| Servidor con recarga | `docker compose up -d db` y `venv/bin/python manage.py runserver` |
| Logs | `docker compose logs -f web` |

- Las migraciones de la base real se aplican **solo dentro del contenedor**; desde el `venv`, solo contra la base de pruebas.
- Nunca `docker compose down -v` por costumbre. Los datos solo se pierden si se borra `data/`.

### 12.2 Producción

- Proxy con HTTPS delante; `DJANGO_HTTPS=True`, `DJANGO_PROXIES=1`, HSTS que parte en 1 día y sube a 1 año.
- `APP_RESTART=unless-stopped` y rotación de logs de Docker (`/etc/docker/daemon.json`).
- **Actualizar:** respaldo previo, `docker compose build --pull`, `docker compose run --rm web python manage.py migrate` **antes** de reiniciar, `docker compose up -d` y comprobar `/salud/`.
- **Respaldos** con `pg_dump -Fc` (nunca copiando `data/postgres` en uso), cifrados, fuera del servidor (7 diarios, 4 semanales, 12 mensuales) y con una **restauración de prueba cada mes**. El `.env` va en un gestor de secretos, no con los respaldos.
- **Datos personales:** plazos de retención configurables (ley aplicable; en Chile, Ley 21.719), una limpieza programada que queda registrada y `--simular` para contar antes de borrar.

---

## 13. Listas de comprobación

### Proyecto nuevo

- [ ] Estructura de §3, `Dockerfile` y `compose.yaml` de §9, `settings.py` de §8.1.
- [ ] `.env.example`, `.gitignore`, `.dockerignore`, `pyproject.toml`, `requirements*.txt` con versiones fijas.
- [ ] Bootstrap, Bootstrap Icons y HTMX en `static/vendor/`, verificados, con `VERSIONES.md`.
- [ ] `base.html` con salto al contenido, menú desde `core/menu.py`, `htmx-config` y `hx-headers`.
- [ ] Login propio, `/salud/`, páginas de error en español.
- [ ] Tests de las reglas del proyecto (§10).
- [ ] `docs/` con PRD, ARQUITECTURA, DECISIONES, DESARROLLO, PRODUCCION, HISTORIAL e ITERACION_0.

### Pantalla nueva

- [ ] Vista como **función**, con el decorador del método HTTP y sus permisos.
- [ ] ¿Pública? Solo con `@login_not_required` y su decisión registrada.
- [ ] Plantilla que extiende `base.html`, sin código en línea, en español.
- [ ] Listas con `render_htmx` y `core/listas.py`; fragmentos en `templates/<app>/parciales/`.
- [ ] Íconos con `aria-hidden`, estados con texto, tablas con `<caption>` y `<th scope>`.
- [ ] Sección nueva en `core/menu.py`.
- [ ] Tests en `test_files/`, incluidos los permisos.

### Modelo nuevo

- [ ] Hereda de `ModeloBase`; estados con `TextChoices`.
- [ ] Registrado en el admin y en la auditoría, sin campos sensibles.
- [ ] Migración generada con `makemigrations`, sin editar.
- [ ] ¿Se borra o se desactiva? `PROTECT` donde el historial importa.
- [ ] ¿Guarda datos personales? Plazo de retención.

### Cierre de un paso

- [ ] `pytest` en verde (anotar cuántos) y `ruff check .` limpio.
- [ ] Revisión en navegador si cambió la interfaz.
- [ ] Decisiones en `DECISIONES.md`, resultado en `ITERACION_N.md` y los demás documentos al día.
- [ ] Mensaje de commit sugerido al usuario, que hace el commit.

### Cierre de una iteración

- [ ] Estado "cerrada" con fechas en `ITERACION_N.md` y su fila en `HISTORIAL.md`.
- [ ] Propuesta o preguntas para la iteración siguiente.
- [ ] Desde aquí, el documento no se reescribe.
