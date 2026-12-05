"""Piezas comunes de los modelos."""

from django.core.validators import URLValidator
from django.db import models


class ModeloBase(models.Model):
    """Todo modelo del proyecto hereda de aquí: sabe cuándo se creó y cuándo cambió."""

    creado = models.DateTimeField('creado', auto_now_add=True)
    modificado = models.DateTimeField('modificado', auto_now=True)

    class Meta:
        abstract = True


class CampoURL(models.URLField):
    """Dirección web: solo http y https, y si se escribe sin esquema se completa con https://.

    SEG-3: nunca javascript:, file: ni ftp:. Todo enlace del proyecto usa este campo.
    """

    default_validators = [URLValidator(schemes=['http', 'https'])]

    def __init__(self, *args, **kwargs):
        kwargs.setdefault('max_length', 500)
        super().__init__(*args, **kwargs)

    def formfield(self, **kwargs):
        return super().formfield(**{'assume_scheme': 'https', **kwargs})
