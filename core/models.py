"""Piezas comunes de los modelos."""

from django.db import models


class ModeloBase(models.Model):
    """Todo modelo del proyecto hereda de aquí: sabe cuándo se creó y cuándo cambió."""

    creado = models.DateTimeField('creado', auto_now_add=True)
    modificado = models.DateTimeField('modificado', auto_now=True)

    class Meta:
        abstract = True
