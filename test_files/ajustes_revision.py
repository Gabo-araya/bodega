"""Ajustes para la revisión en navegador: base de datos aparte y estáticos sin manifiesto.

Los usa test_files/revision_navegador.py. Nunca apuntan a la base real.
"""

import tempfile
from pathlib import Path

from core.settings import *  # noqa: F403
from core.settings import DATABASES, STORAGES

BASE_PRUEBAS = 'bodega_pruebas'
# Adjuntos de la revisión: carpeta temporal que se vacía en cada corrida, nunca data/media.
MEDIA_ROOT = Path(tempfile.gettempdir()) / 'bodega_revision_media'

DATABASES['default']['NAME'] = BASE_PRUEBAS
# runserver --insecure sirve los estáticos desde static/, sin collectstatic.
STORAGES = {
    **STORAGES,
    'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
}
