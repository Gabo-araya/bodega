"""Ajustes para la revisión en navegador: base de datos aparte y estáticos sin manifiesto.

Los usa test_files/revision_navegador.py. Nunca apuntan a la base real.
"""

from core.settings import *  # noqa: F403
from core.settings import DATABASES, STORAGES

BASE_PRUEBAS = 'bodega_pruebas'

DATABASES['default']['NAME'] = BASE_PRUEBAS
# runserver --insecure sirve los estáticos desde static/, sin collectstatic.
STORAGES = {
    **STORAGES,
    'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
}
