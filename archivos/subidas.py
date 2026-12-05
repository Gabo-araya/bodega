"""Corta una subida que pasa del tamaño máximo mientras llega (D-017).

Sin esto, Django escribiría el archivo completo en /tmp (memoria, en el contenedor) antes de
que el formulario pudiera rechazarlo. Con SkipFile se descarta el resto de ese archivo sin
guardarlo, pero los demás campos del formulario siguen llegando.
"""

from django.conf import settings
from django.core.files.uploadhandler import FileUploadHandler, SkipFile

_ATRIBUTO = '_bodega_archivos_excedidos'


def excedidos(request):
    """Nombres de los campos de archivo que se cortaron por tamaño en esta petición."""
    return getattr(request, _ATRIBUTO, frozenset())


class LimiteDeTamano(FileUploadHandler):
    def new_file(self, field_name, *args, **kwargs):
        super().new_file(field_name, *args, **kwargs)
        self.recibidos = 0

    def receive_data_chunk(self, raw_data, start):
        self.recibidos += len(raw_data)
        if self.recibidos > settings.ADJUNTOS_TAMANO_MAXIMO:
            setattr(self.request, _ATRIBUTO, excedidos(self.request) | {self.field_name})
            raise SkipFile
        return raw_data  # Sigue al manejador siguiente, que lo guarda

    def file_complete(self, file_size):
        return None  # El archivo lo arma el manejador siguiente
