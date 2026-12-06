"""Adjuntos: fotos, diagramas, datasheets y manuales (PRD §5.7, D-005, D-017)."""

import uuid
from functools import reduce
from operator import or_

from django.db import models, transaction
from django.db.models import OuterRef, Subquery
from django.db.models.functions import Coalesce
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


# D-005: los dueños posibles de un adjunto, cada uno con su clave foránea en Adjunto.
DUENOS = ('componente', 'pedido', 'proyecto', 'entrada', 'ubicacion')  # ubicacion: D-060


def _solo_uno_de(campos):
    """Q que exige que exactamente uno de los campos tenga valor."""
    return reduce(
        or_, (models.Q(**{f'{c}__isnull': c != elegido for c in campos}) for elegido in campos)
    )


class Adjunto(ModeloBase):
    # D-005: una clave foránea por cada dueño posible (DUENOS) y una restricción "exactamente uno".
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
    entrada = models.ForeignKey(
        'proyectos.EntradaBitacora',
        verbose_name='entrada de bitácora',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='adjuntos',
    )
    # D-060: fotos de una ubicación (la caja, el cajón), para encontrarla en el taller.
    ubicacion = models.ForeignKey(
        'inventario.Ubicacion',
        verbose_name='ubicación',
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
                condition=_solo_uno_de(DUENOS),
                name='adjunto_con_un_solo_dueno',
                violation_error_message=(
                    'Un adjunto pertenece a un solo dueño: un componente, un pedido, un proyecto, '
                    'una entrada de bitácora o una ubicación.'
                ),
            )
        ]

    def __str__(self):
        return self.titulo

    @property
    def dueno(self):
        """El objeto al que pertenece. Cada dueño ofrece get_absolute_url() y migas()."""
        return next(filter(None, (getattr(self, d) for d in DUENOS)), None)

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

    @property
    def es_markdown(self):
        return self.extension == 'md'

    def url_lectura(self):
        """Dónde se lee dentro de Bodega: el PDF en el visor del navegador; el Markdown
        formateado (D-061). Lo demás solo se descarga: ''."""
        if self.es_markdown:
            return reverse('archivos:leer', args=[self.pk])
        return self.get_absolute_url() if self.forma == 'pdf' else ''

    def url_miniatura(self):
        return reverse('archivos:miniatura', args=[self.pk]) if self.miniatura else ''


def fotos(adjuntos):
    """Las fotos (con miniatura) de `adjuntos`, en el orden en que su página las muestra: la
    primera es la que se usa cuando no se eligió una (D-057, D-060, D-062)."""
    return (
        adjuntos.filter(forma=IMAGEN).exclude(miniatura='').order_by(*Adjunto._meta.ordering, 'pk')
    )


def foto_de_lista(dueno, elegida, referencia='pk'):
    """La foto que representa a cada `dueno` en las listas: la marcada con la estrella
    (`elegida`, p. ej. 'foto_id'; D-057, D-062, D-067) o, si no hay, la primera de sus fotos."""
    return Coalesce(elegida, primera_foto(dueno, referencia))


def primera_foto(dueno, referencia='pk'):
    """Subconsulta: el id de la primera foto de cada `dueno` (p. ej., 'componente').
    `referencia`: el campo de la consulta de afuera que apunta al dueño."""
    return Subquery(fotos(Adjunto.objects.filter(**{dueno: OuterRef(referencia)})).values('pk')[:1])


@receiver(post_delete, sender=Adjunto)
def borrar_archivos(sender, instance, **kwargs):
    """Al borrar un adjunto, sus archivos se borran del disco, pero solo si la transacción se
    confirma: si se revierte, la fila vuelve y sus archivos tienen que seguir ahí."""
    for campo in (instance.archivo, instance.miniatura):
        if campo:
            nombre, almacen = campo.name, campo.storage
            transaction.on_commit(lambda n=nombre, a=almacen: a.delete(n))
