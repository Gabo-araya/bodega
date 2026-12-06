"""Agentes de IA (iteración 13, D-069): sus tokens y el historial de lo que hacen.

Un token se guarda solo como su huella SHA-256: el token mismo se muestra una vez, al crearlo, y
no se puede recuperar. Como es largo y al azar (secrets), la huella sin sal basta y permite
buscarlo directo. Un token se revoca, no se borra: el historial de sus acciones queda.
"""

import hashlib
import secrets

from django.conf import settings
from django.db import models
from django.utils import timezone

from core.models import ModeloBase

PREFIJO = 'bdg_'  # Para reconocer un token de Bodega si aparece donde no debe
LARGO_VISIBLE = 12  # «bdg_» y 8 caracteres más: lo que se muestra para reconocerlo


def huella(secreto):
    return hashlib.sha256(secreto.encode()).hexdigest()


class Permiso(models.TextChoices):
    LECTURA = 'lectura', 'Solo lectura'
    ESCRITURA = 'escritura', 'Lectura, crear y editar (sin eliminar)'


class TokenAgente(ModeloBase):
    nombre = models.CharField(
        'nombre', max_length=60, help_text='Para reconocerlo. Ej.: Claude Code en el M720q.'
    )
    permiso = models.CharField('permiso', max_length=10, choices=Permiso, default=Permiso.LECTURA)
    prefijo = models.CharField('comienza con', max_length=LARGO_VISIBLE, editable=False)
    huella = models.CharField(max_length=64, unique=True, editable=False)
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name='creado por',
        null=True,
        on_delete=models.SET_NULL,
        related_name='+',
        editable=False,
    )
    ultimo_uso = models.DateTimeField('último uso', null=True, blank=True, editable=False)
    revocado = models.DateTimeField('revocado', null=True, blank=True, editable=False)

    class Meta:
        verbose_name = 'token de agente'
        verbose_name_plural = 'tokens de agentes'
        ordering = ['revocado', '-creado']

    def __str__(self):
        return f'{self.nombre} ({self.prefijo}…)'

    @property
    def activo(self):
        return self.revocado is None

    @classmethod
    def crear(cls, nombre, permiso, usuario):
        """(token guardado, secreto). El secreto no se guarda: hay que mostrarlo ahora."""
        secreto = PREFIJO + secrets.token_urlsafe(32)
        token = cls.objects.create(
            nombre=nombre,
            permiso=permiso,
            prefijo=secreto[:LARGO_VISIBLE],
            huella=huella(secreto),
            creado_por=usuario,
        )
        return token, secreto

    @classmethod
    def autenticar(cls, secreto):
        """El token activo con ese secreto, o None."""
        if not secreto or not secreto.startswith(PREFIJO):
            return None
        return cls.objects.filter(huella=huella(secreto), revocado__isnull=True).first()

    def revocar(self):
        if self.revocado is None:
            self.revocado = timezone.now()
            self.save(update_fields=['revocado', 'modificado'])


class AccionAgente(models.Model):
    """Una llamada de un agente a la API, también las rechazadas. Solo se agregan."""

    token = models.ForeignKey(
        TokenAgente,
        verbose_name='token',
        null=True,  # Sin token válido: se registra igual, sin a quién atribuirla
        on_delete=models.PROTECT,
        related_name='acciones',
    )
    cuando = models.DateTimeField('cuándo', auto_now_add=True, db_index=True)
    herramienta = models.CharField('herramienta', max_length=60)
    metodo = models.CharField('método', max_length=8)
    ruta = models.CharField('ruta', max_length=300)
    parametros = models.JSONField('parámetros', default=dict, blank=True)
    estado = models.PositiveSmallIntegerField('código de respuesta')
    resultado = models.CharField('resultado', max_length=300, blank=True)
    ip = models.GenericIPAddressField('IP', null=True, blank=True)
    duracion_ms = models.PositiveIntegerField('duración (ms)', default=0)

    class Meta:
        verbose_name = 'acción de agente'
        verbose_name_plural = 'acciones de agentes'
        ordering = ['-cuando', '-pk']

    def __str__(self):
        return f'{self.herramienta} · {self.estado}'

    @property
    def exitosa(self):
        return self.estado < 400
