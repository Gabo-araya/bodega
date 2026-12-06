"""Proyectos DIY: sin fechas límite, con objetivos, tareas y materiales (PRD §5.4, D-022)."""

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone

from core.models import CampoURL, ModeloBase


class EstadoProyecto(models.TextChoices):
    """PRY-2: sin plazos. Solo se registra cuándo cambió (CambioEstado)."""

    IDEA = 'idea', 'Idea'
    PLANIFICACION = 'planificacion', 'En planificación'
    EN_CURSO = 'en_curso', 'En curso'
    EN_PAUSA = 'en_pausa', 'En pausa'
    FUNCIONANDO = 'funcionando', 'Funcionando'
    ABANDONADO = 'abandonado', 'Abandonado'


# D-022: lo asignado a estos proyectos deja de reservar.
ESTADOS_QUE_NO_RESERVAN = (EstadoProyecto.ABANDONADO,)


class Proyecto(ModeloBase):
    nombre = models.CharField('nombre', max_length=120, unique=True)
    resumen = models.CharField(
        'resumen', max_length=200, blank=True, help_text='Una línea: qué hace y para qué.'
    )
    descripcion = models.TextField(
        'descripción', blank=True, help_text='En Markdown: la idea, cómo funciona, decisiones.'
    )
    estado = models.CharField(
        'estado', max_length=14, choices=EstadoProyecto, default=EstadoProyecto.IDEA
    )
    repositorio = CampoURL('repositorio', blank=True, help_text='Dónde está su código.')
    # BLG-5, D-047: dónde y cuándo se publicó su artículo. Bodega no publica: solo lo anota.
    url_publicacion = CampoURL(
        'dónde se publicó', blank=True, help_text='La dirección del artículo publicado.'
    )
    fecha_publicacion = models.DateField(
        'cuándo se publicó', null=True, blank=True, help_text='Vacía: hoy.'
    )
    etiquetas = models.ManyToManyField(
        'core.Etiqueta', verbose_name='etiquetas', blank=True, related_name='proyectos'
    )
    # D-023: una de sus fotos adjuntas. Si se quita la foto, queda sin portada.
    portada = models.ForeignKey(
        'archivos.Adjunto',
        verbose_name='portada',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )

    class Meta:
        verbose_name = 'proyecto'
        verbose_name_plural = 'proyectos'
        ordering = ['nombre']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Desde __dict__: si el estado vino diferido, no se dispara una consulta por proyecto.
        self._estado_guardado = self.__dict__.get('estado') if self.pk else None

    def __str__(self):
        return self.nombre

    def get_absolute_url(self):
        return reverse('proyectos:proyecto', args=[self.pk])

    def url_adjuntos(self):
        return reverse('proyectos:archivos', args=[self.pk])

    def migas(self):
        """Ruta de navegación hasta este proyecto: [(texto, url)]."""
        return [('Proyectos', reverse('proyectos:lista')), (self.nombre, self.get_absolute_url())]

    def clean(self):
        super().clean()
        if self.portada_id and (self.portada.proyecto_id != self.pk or not self.portada.es_imagen):
            raise ValidationError({'portada': 'La portada debe ser una foto de este proyecto.'})

    def save(self, *args, **kwargs):
        """PRY-2: cada cambio de estado queda registrado, con su fecha."""
        anterior = self._estado_guardado
        super().save(*args, **kwargs)
        if anterior != self.estado and 'estado' in self.__dict__:
            CambioEstado.objects.create(proyecto=self, anterior=anterior or '', nuevo=self.estado)
            self._estado_guardado = self.estado


class Relacion(ModeloBase):
    """PRY-9, D-045: dos proyectos relacionados («versión 2 de», «usa su módulo»), con una nota
    libre. En ambos sentidos y sin cadenas; el par se guarda una vez, con el menor `pk` primero
    (core/pares.py)."""

    proyecto_a = models.ForeignKey(Proyecto, on_delete=models.CASCADE, related_name='+')
    proyecto_b = models.ForeignKey(Proyecto, on_delete=models.CASCADE, related_name='+')
    nota = models.CharField(
        'nota', max_length=120, blank=True, help_text='Ej.: versión 2; usa su módulo de riego.'
    )

    class Meta:
        verbose_name = 'relación entre proyectos'
        verbose_name_plural = 'relaciones entre proyectos'
        constraints = [
            models.CheckConstraint(
                condition=models.Q(proyecto_a__lt=models.F('proyecto_b')),
                name='relacion_ordenada',
                violation_error_message='Un proyecto no se relaciona consigo mismo.',
            ),
            models.UniqueConstraint(
                fields=['proyecto_a', 'proyecto_b'],
                name='relacion_unica',
                violation_error_message='Ya están relacionados.',
            ),
        ]

    def __str__(self):
        return f'{self.proyecto_a} – {self.proyecto_b}'


class CambioEstado(ModeloBase):
    proyecto = models.ForeignKey(
        Proyecto, on_delete=models.CASCADE, related_name='cambios_de_estado'
    )
    anterior = models.CharField(
        'estado anterior', max_length=14, choices=EstadoProyecto, blank=True
    )
    nuevo = models.CharField('estado nuevo', max_length=14, choices=EstadoProyecto)

    class Meta:
        verbose_name = 'cambio de estado'
        verbose_name_plural = 'cambios de estado'
        ordering = ['-creado', '-pk']

    def __str__(self):
        return f'{self.proyecto}: {self.get_anterior_display() or "—"} → {self.get_nuevo_display()}'


class EstadoObjetivo(models.TextChoices):
    PENDIENTE = 'pendiente', 'Pendiente'
    CUMPLIDO = 'cumplido', 'Cumplido'
    DESCARTADO = 'descartado', 'Descartado'


class Objetivo(ModeloBase):
    proyecto = models.ForeignKey(Proyecto, on_delete=models.CASCADE, related_name='objetivos')
    texto = models.CharField('objetivo', max_length=250)
    estado = models.CharField(
        'estado', max_length=10, choices=EstadoObjetivo, default=EstadoObjetivo.PENDIENTE
    )
    nota_resultado = models.TextField(
        'cómo resultó', blank=True, help_text='Cómo se logró o por qué se descartó.'
    )
    orden = models.PositiveSmallIntegerField('orden', default=0)

    class Meta:
        verbose_name = 'objetivo'
        verbose_name_plural = 'objetivos'
        ordering = ['orden', 'pk']

    def __str__(self):
        return self.texto


class EstadoTarea(models.TextChoices):
    PENDIENTE = 'pendiente', 'Pendiente'
    EN_CURSO = 'en_curso', 'En curso'
    HECHA = 'hecha', 'Hecha'
    DESCARTADA = 'descartada', 'Descartada'


class Tarea(ModeloBase):
    proyecto = models.ForeignKey(Proyecto, on_delete=models.CASCADE, related_name='tareas')
    objetivo = models.ForeignKey(
        Objetivo,
        verbose_name='objetivo',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tareas',
    )
    titulo = models.CharField('tarea', max_length=200)
    detalle = models.TextField('detalle', blank=True)
    estado = models.CharField(
        'estado', max_length=10, choices=EstadoTarea, default=EstadoTarea.PENDIENTE
    )
    orden = models.PositiveSmallIntegerField('orden', default=0)

    class Meta:
        verbose_name = 'tarea'
        verbose_name_plural = 'tareas'
        ordering = ['orden', 'pk']

    def __str__(self):
        return self.titulo

    def clean(self):
        super().clean()
        if self.objetivo_id and self.objetivo.proyecto_id != self.proyecto_id:
            raise ValidationError({'objetivo': 'El objetivo debe ser de este proyecto.'})


class Situacion(models.TextChoices):
    """D-022."""

    CONSIDERADO = 'considerado', 'Considerado'
    ASIGNADO = 'asignado', 'Asignado (reservado)'
    INSTALADO = 'instalado', 'Instalado'


class Material(ModeloBase):
    """PRY-5: lista de materiales. Asignado reserva; instalado ya salió del inventario."""

    proyecto = models.ForeignKey(Proyecto, on_delete=models.CASCADE, related_name='materiales')
    componente = models.ForeignKey(
        'inventario.Componente', on_delete=models.PROTECT, related_name='materiales'
    )
    cantidad = models.PositiveIntegerField('cantidad', validators=[MinValueValidator(1)])
    rol = models.CharField(
        'rol', max_length=120, blank=True, help_text='Ej.: sensor de temperatura, alimentación.'
    )
    situacion = models.CharField(
        'situación', max_length=12, choices=Situacion, default=Situacion.CONSIDERADO
    )
    nota = models.CharField('nota', max_length=250, blank=True)

    class Meta:
        verbose_name = 'material'
        verbose_name_plural = 'materiales'
        ordering = ['pk']

    def __str__(self):
        return f'{self.cantidad} × {self.componente} en {self.proyecto}'


class TipoEntrada(models.TextChoices):
    """BIT-2. Cada tipo se muestra con ícono y texto, nunca solo con color."""

    AVANCE = 'avance', 'Avance'
    ERROR = 'error', 'Error'
    ACIERTO = 'acierto', 'Acierto'
    APRENDIZAJE = 'aprendizaje', 'Aprendizaje'
    DECISION = 'decision', 'Decisión'
    NOTA = 'nota', 'Nota'


class EntradaBitacora(ModeloBase):
    """BIT-1…3, BIT-5, BIT-7: lo que pasó en un proyecto, para escribir después el artículo."""

    proyecto = models.ForeignKey(Proyecto, on_delete=models.CASCADE, related_name='bitacora')
    fecha = models.DateTimeField(
        'fecha', default=timezone.now, help_text='Cuándo pasó: se puede anotar después.'
    )
    tipo = models.CharField('tipo', max_length=12, choices=TipoEntrada, default=TipoEntrada.AVANCE)
    titulo = models.CharField(
        'título', max_length=150, blank=True, help_text='Opcional: si falta, se usa el texto.'
    )
    texto = models.TextField('texto', help_text='Qué pasó. En Markdown.')
    # BIT-5: solo para los errores, para escribir después "lo que salió mal".
    sintoma = models.TextField('síntoma', blank=True, help_text='Qué se veía.')
    causa = models.TextField('causa', blank=True, help_text='Por qué pasaba.')
    solucion = models.TextField('solución', blank=True, help_text='Qué lo arregló.')
    publicable = models.BooleanField(
        'publicable', default=False, help_text='Puede salir en un artículo del blog.'
    )
    # BIT-4, D-040: lo que la entrada cita, del mismo proyecto (lo revisa el formulario).
    componentes = models.ManyToManyField(
        'inventario.Componente', verbose_name='componentes', blank=True, related_name='citado_en'
    )
    objetivos = models.ManyToManyField(
        Objetivo, verbose_name='objetivos', blank=True, related_name='citado_en'
    )
    tareas = models.ManyToManyField(
        Tarea, verbose_name='tareas', blank=True, related_name='citada_en'
    )

    class Meta:
        verbose_name = 'entrada de bitácora'
        verbose_name_plural = 'entradas de bitácora'
        ordering = ['-fecha', '-pk']

    def __str__(self):
        return self.titulo or self.resumen

    @property
    def resumen(self):
        """El título, o el comienzo del texto si no tiene."""
        if self.titulo:
            return self.titulo
        linea = next((r.strip(' #>*-') for r in self.texto.splitlines() if r.strip()), '')
        return linea if len(linea) <= 80 else linea[:79].rstrip() + '…'

    @property
    def texto_mas_que_resumen(self):
        """Si el texto dice más que el resumen (si no, en una lista basta el resumen)."""
        return bool(self.titulo) or self.texto.strip() != self.resumen

    def get_absolute_url(self):
        return reverse('proyectos:entrada', args=[self.proyecto_id, self.pk])

    def url_adjuntos(self):
        return self.get_absolute_url()

    def migas(self):
        return [
            *self.proyecto.migas(),
            ('Bitácora', reverse('proyectos:bitacora', args=[self.proyecto_id])),
            (str(self), self.get_absolute_url()),
        ]

    def clean(self):
        super().clean()
        if self.tipo != TipoEntrada.ERROR and (self.sintoma or self.causa or self.solucion):
            raise ValidationError(
                'Síntoma, causa y solución son para las entradas de tipo «Error».'
            )
