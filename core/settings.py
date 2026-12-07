"""Configuración de Bodega.

Toda la configuración vive aquí; los secretos y lo que cambia entre equipos salen de .env
(metodología §8.1). Lo inseguro se pide a propósito: si una variable falta, gana la opción segura.
"""

from pathlib import Path

import environ
from csp.constants import NONE, SELF
from django.contrib.messages import constants as mensajes
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent

env = environ.Env()
# No reemplaza lo que ya viene en el entorno: dentro de Docker, compose.yaml manda.
environ.Env.read_env(BASE_DIR / '.env')

# --- Núcleo ---

SECRET_KEY = env.str('DJANGO_SECRET_KEY')  # Obligatoria: sin ella no arranca
DEBUG = env.bool('DJANGO_DEBUG', default=False)  # Modo seguro si se olvida
if not DEBUG and (SECRET_KEY.startswith('cambiar') or len(SECRET_KEY) < 50):
    raise ImproperlyConfigured('DJANGO_SECRET_KEY es de ejemplo o demasiado corta.')

# D-012: este equipo y su IP en la red de la casa.
ALLOWED_HOSTS = env.list('DJANGO_ALLOWED_HOSTS', default=['localhost', '127.0.0.1'])

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.postgres',  # Búsqueda sin tildes: el lookup unaccent (D-033)
    'django_htmx',
    'csp',
    'axes',
    'auditlog',
    'core',
    'inventario',
    'archivos',
    'compras',
    'proyectos',
    'agentes',  # D-069: tokens de agentes de IA y su historial
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    # Toda vista exige sesión; las públicas se marcan con @login_not_required.
    'django.contrib.auth.middleware.LoginRequiredMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'csp.middleware.CSPMiddleware',
    'django_htmx.middleware.HtmxMiddleware',
    'auditlog.middleware.AuditlogMiddleware',
    # Axes va al final, como pide su documentación.
    'axes.middleware.AxesMiddleware',
]

ROOT_URLCONF = 'core.urls'
WSGI_APPLICATION = 'core.wsgi.application'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'core.context_processors.menu',
            ],
        },
    },
]

# --- Base de datos ---

DATABASES = {'default': env.db('DATABASE_URL')}
DATABASES['default']['CONN_MAX_AGE'] = 60
DATABASES['default']['CONN_HEALTH_CHECKS'] = True

# --- Autenticación ---

LOGIN_URL = 'entrar'
LOGIN_REDIRECT_URL = 'inicio'
LOGOUT_REDIRECT_URL = 'entrar'

AUTHENTICATION_BACKENDS = [
    'axes.backends.AxesStandaloneBackend',  # Primero: corta los intentos bloqueados
    'django.contrib.auth.backends.ModelBackend',
]

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
        'OPTIONS': {'min_length': 12},
    },
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# Fuerza bruta: 5 intentos bloquean la combinación usuario + IP por 1 hora. Bloquear solo el
# usuario permitiría dejar bloqueada una cuenta ajena.
AXES_FAILURE_LIMIT = 5
AXES_COOLOFF_TIME = 1  # Horas
AXES_LOCKOUT_PARAMETERS = [['username', 'ip_address']]
AXES_RESET_ON_SUCCESS = True
AXES_LOCKOUT_TEMPLATE = 'bloqueado.html'

# --- Sesión y cookies ---

SESSION_COOKIE_AGE = 60 * 60 * 24 * 30  # 30 días (D-079, pedido del usuario)
# Nombres propios: el navegador no separa las cookies por puerto, y otro Django en el mismo
# equipo (vigía, en localhost:8000) usa los nombres por defecto: su `sessionid` pisaba el de
# Bodega y cerraba la sesión (iteración 15, D-077).
SESSION_COOKIE_NAME = 'bodega_sesion'
CSRF_COOKIE_NAME = 'bodega_csrf'
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = True  # Con HTMX el token va en hx-headers

# --- Cabeceras de seguridad ---

X_FRAME_OPTIONS = 'DENY'
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = 'same-origin'
SECURE_CROSS_ORIGIN_OPENER_POLICY = 'same-origin'

# Sin 'unsafe-inline' ni 'unsafe-eval': nada de código en línea en las plantillas.
# data: en img-src es para los íconos SVG que Bootstrap trae dentro de su CSS.
CONTENT_SECURITY_POLICY = {
    'DIRECTIVES': {
        'default-src': [SELF],
        'script-src': [SELF],
        'style-src': [SELF],
        'img-src': [SELF, 'data:'],
        'font-src': [SELF],
        'connect-src': [SELF],
        'form-action': [SELF],
        'frame-ancestors': [NONE],
        'base-uri': [NONE],
        'object-src': [NONE],
    }
}

if env.bool('DJANGO_HTTPS', default=False):  # Detrás de un proxy con HTTPS
    SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = True
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SECURE_HSTS_SECONDS = env.int('DJANGO_HSTS_SEGUNDOS', default=0)  # 1 día al inicio
else:
    # D-012: solo en la red de la casa, sin HTTPS (riesgo aceptado en DECISIONES.md). Estos
    # avisos de `check --deploy` piden HTTPS, cookies seguras y HSTS.
    SILENCED_SYSTEM_CHECKS = [
        'security.W004',  # HSTS
        'security.W008',  # Redirección a HTTPS
        'security.W012',  # SESSION_COOKIE_SECURE
        'security.W016',  # CSRF_COOKIE_SECURE
    ]

# --- Auditoría ---

# Los modelos de cada app se suman aquí, excluyendo campos sensibles o ruidosos.
AUDITLOG_INCLUDE_TRACKING_MODELS = (
    {'model': 'auth.user', 'exclude_fields': ['password', 'last_login']},
    'auth.group',
    'inventario.categoria',
    'inventario.ubicacion',
    'inventario.componente',
    'inventario.especificacion',
    'inventario.enlace',
    'inventario.existencia',
    'archivos.adjunto',
    'compras.tienda',
    'compras.pedido',
    'compras.lineapedido',
    'compras.porcomprar',
    'core.etiqueta',
    'core.notaayuda',
    'core.temapropio',
    'inventario.ajusteinventario',
    'proyectos.proyecto',
    'proyectos.cambioestado',
    'proyectos.objetivo',
    'proyectos.tarea',
    'proyectos.material',
    'proyectos.entradabitacora',
)

# --- Idioma y zona horaria ---

LANGUAGE_CODE = 'es'
FORMAT_MODULE_PATH = ['core.formatos']  # Separador de miles chileno
TIME_ZONE = 'America/Santiago'
USE_I18N = True
USE_TZ = True

# --- Archivos ---

STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [BASE_DIR / 'static']
# DOC-5: los archivos subidos no se publican en una URL; los entregará una vista con sesión.
MEDIA_ROOT = BASE_DIR / 'data' / 'media'

# D-017: tamaño máximo de un adjunto. Las subidas de más de 2,5 MB pasan por /tmp (tmpfs en
# el contenedor).
ADJUNTOS_TAMANO_MAXIMO = 50 * 1024 * 1024
FILE_UPLOAD_HANDLERS = [
    'archivos.subidas.LimiteDeTamano',  # Corta lo que pasa del máximo mientras llega
    'django.core.files.uploadhandler.MemoryFileUploadHandler',
    'django.core.files.uploadhandler.TemporaryFileUploadHandler',
]

STORAGES = {
    # Adjuntos legibles solo por el usuario del contenedor y su grupo. Solo aquí y no con
    # FILE_UPLOAD_PERMISSIONS: eso también alcanza a collectstatic, que corre como root.
    'default': {
        'BACKEND': 'django.core.files.storage.FileSystemStorage',
        'OPTIONS': {'file_permissions_mode': 0o640, 'directory_permissions_mode': 0o750},
    },
    'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage'},
}

# --- Interfaz ---

MESSAGE_TAGS = {mensajes.ERROR: 'danger'}  # Clases de alerta de Bootstrap
