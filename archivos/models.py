"""Adjuntos: fotos, diagramas, datasheets y manuales (PRD §5.7, D-005, D-017)."""

import uuid

from django.db import models, transaction
from django.db.models.signals import post_delete
from django.dispatch import receiver
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

from archivos.revision import DESCARGA, IMAGEN, PDF
from core.models import ModeloBase


def ruta_archivo(adjunto, nombre):
    """El nombre en disco lo genera el sistema: nunca el que trae el archivo (metodología §8.2)."""
    hoy = timezone.localdate()
    return f'adjuntos/{hoy:%Y/%m}/{uuid.uuid4().hex}.{adjunto.extension}'


def ruta_miniatura(adjunto, nombre):
    return f'adjuntos/miniaturas/{uuid.uuid4().hex}.webp'


class TipoAdjunto(models.TextChoices):
    FOTO = 'foto', 'Foto'
    DIAGRAMA = 'diagrama', 'Diagrama'
    ESQUEMATICO = 'esquematico', 'Esquemático'
    PINOUT = 'pinout', 'Pinout'
    DATASHEET = 'datasheet', 'Datasheet'
    MANUAL = 'manual', 'Manual'
    CODIGO = 'codigo', 'Código'
    COMPROBANTE = 'comprobante', 'Comprobante'
    CAPTURA = 'captura', 'Captura del producto'
    OTRO = 'otro', 'Otro'


class FormaAdjunto(models.TextChoices):
    """Cómo se entrega; lo decide archivos.revision según el contenido, no el usuario."""

    IMAGEN_ = IMAGEN, 'Imagen'
    PDF_ = PDF, 'PDF'
    DESCARGA_ = DESCARGA, 'Solo descarga'


class Adjunto(ModeloBase):
    # D-005: una clave foránea por cada dueño posible y una restricción "exactamente uno".
    # Hoy son componentes, pedidos y proyectos; la bitácora se suma al existir.
    componente = models.ForeignKey(
        'inventario.Componente',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='adjuntos',
    )
    pedido = models.ForeignKey(
        'compras.Pedido',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='adjuntos',
    )
    proyecto = models.ForeignKey(
        'proyectos.Proyecto',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='adjuntos',
    )
    titulo = models.CharField('título', max_length=120, help_text='Ej.: Pinout, Datasheet.')
    tipo = models.CharField('tipo', max_length=12, choices=TipoAdjunto, default=TipoAdjunto.FOTO)
    texto_alternativo = models.CharField(
        'texto alternativo',
        max_length=250,
        blank=True,
        help_text='Qué muestra la imagen, para quien no la ve. Obligatorio en imágenes.',
    )
    publicable = models.BooleanField(
        'publicable', default=False, help_text='Puede salir en un artículo del blog.'
    )
    archivo = models.FileField(upload_to=ruta_archivo, max_length=200)
    miniatura = models.FileField(upload_to=ruta_miniatura, max_length=200, blank=True)
    forma = models.CharField(max_length=10, choices=FormaAdjunto, editable=False)
    extension = models.CharField(max_length=12, editable=False)
    tipo_contenido = models.CharField(max_length=60, editable=False)
    tamano = models.PositiveBigIntegerField('tamaño', editable=False)

    class Meta:
        verbose_name = 'adjunto'
        verbose_name_plural = 'adjuntos'
        ordering = ['tipo', 'titulo']
        constraints = [
            models.CheckConstraint(
                # Exactamente uno de los dueños (D-005).
                condition=(
                    models.Q(componente__isnull=False, pedido__isnull=True, proyecto__isnull=True)
                    | models.Q(componente__isnull=True, pedido__isnull=False, proyecto__isnull=True)
                    | models.Q(componente__isnull=True, pedido__isnull=True, proyecto__isnull=False)
                ),
                name='adjunto_con_un_solo_dueno',
                violation_error_message=(
                    'Un adjunto pertenece a un solo dueño: un componente, un pedido o un proyecto.'
                ),
            )
        ]

    def __str__(self):
        return self.titulo

    @property
    def dueno(self):
        """El objeto al que pertenece. Cada dueño ofrece get_absolute_url() y migas()."""
        return self.componente or self.pedido or self.proyecto

    def url_dueno(self):
        """Donde se ven los adjuntos del dueño: su ficha, o su pestaña de archivos si la tiene."""
        dueno = self.dueno
        if hasattr(dueno, 'url_adjuntos'):
            return f'{dueno.url_adjuntos()}#adjuntos'
        return f'{dueno.get_absolute_url()}#adjuntos'

    @property
    def es_imagen(self):
        return self.forma == IMAGEN

    @property
    def nombre_descarga(self):
        """Nombre que ve el usuario al descargar: armado por el sistema desde el título."""
        return f'{slugify(self.titulo) or "adjunto"}.{self.extension}'

    def get_absolute_url(self):
        return reverse('archivos:ver', args=[self.pk])

    def url_descarga(self):
        return reverse('archivos:descargar', args=[self.pk])

    def url_miniatura(self):
        return reverse('archivos:miniatura', args=[self.pk]) if self.miniatura else ''


@receiver(post_delete, sender=Adjunto)
def borrar_archivos(sender, instance, **kwargs):
    """Al borrar un adjunto, sus archivos se borran del disco, pero solo si la transacción se
    confirma: si se revierte, la fila vuelve y sus archivos tienen que seguir ahí."""
    for campo in (instance.archivo, instance.miniatura):
        if campo:
            nombre, almacen = campo.name, campo.storage
            transaction.on_commit(lambda n=nombre, a=almacen: a.delete(n))
