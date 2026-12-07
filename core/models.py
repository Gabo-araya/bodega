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


class NotaAyuda(ModeloBase):
    """Iteración 15, D-078: «Mis notas» del usuario en un tema de la ayuda. Los temas son archivos
    (core/textos_ayuda/) que se actualizan con el código; las notas son del usuario y viven aparte,
    así nunca chocan. Una por tema, por su slug."""

    tema = models.SlugField('tema', max_length=80, unique=True)
    texto = models.TextField('mis notas', blank=True)

    class Meta:
        verbose_name = 'nota de la ayuda'
        verbose_name_plural = 'notas de la ayuda'

    def __str__(self):
        return self.tema


class TemaPropio(ModeloBase):
    """Iteración 15, D-078: un tema de la ayuda escrito por el usuario. Su slug se fija al crearlo
    (la dirección no cambia al renombrarlo) y no repite el de un tema de archivo."""

    titulo = models.CharField('título', max_length=120)
    slug = models.SlugField('dirección', max_length=80, unique=True)
    texto = models.TextField('texto', blank=True, help_text='En Markdown.')

    class Meta:
        verbose_name = 'tema propio de la ayuda'
        verbose_name_plural = 'temas propios de la ayuda'
        ordering = ['titulo']

    def __str__(self):
        return self.titulo

    def get_absolute_url(self):
        return reverse('ayuda_tema', args=[self.slug])
