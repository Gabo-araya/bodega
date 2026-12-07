"""Piezas comunes de los modelos."""

from django.core.validators import URLValidator
from django.db import models
from django.db.models.functions import Lower
from django.urls import reverse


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


class Etiqueta(ModeloBase):
    """D-006, D-025, D-038: etiquetas libres, compartidas por proyectos y componentes."""

    nombre = models.CharField('nombre', max_length=40)

    class Meta:
        verbose_name = 'etiqueta'
        verbose_name_plural = 'etiquetas'
        ordering = ['nombre']
        constraints = [
            models.UniqueConstraint(
                Lower('nombre'),
                name='etiqueta_unica_sin_mayusculas',
                violation_error_message='Ya existe esa etiqueta.',
            )
        ]

    def __str__(self):
        return self.nombre

    def get_absolute_url(self):
        """Iteración 14, D-074: su página, con sus componentes y proyectos."""
        return reverse('etiquetas:etiqueta', args=[self.pk])
