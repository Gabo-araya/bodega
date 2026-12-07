"""Catálogo de componentes y existencias (PRD §5.1 y §5.2)."""

from collections import defaultdict

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, IntegerField, OuterRef, Subquery, Sum
from django.db.models.functions import Coalesce
from django.urls import reverse

from core.models import CampoURL, ModeloBase

SEPARADOR_RUTA = ' › '


class Jerarquia(ModeloBase):
    """Nodo de un árbol editable en el admin: categorías y ubicaciones.

    El árbol es poco profundo (dos o tres niveles), así que la ruta se arma subiendo por los
    padres, sin bibliotecas de árboles.
    """

    nombre = models.CharField('nombre', max_length=80)
    padre = models.ForeignKey(
        'self',
        verbose_name='dentro de',
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name='hijas',
    )
    orden = models.PositiveSmallIntegerField(
        'orden', default=0, help_text='Las de menor número aparecen primero.'
    )

    class Meta:
        abstract = True
        ordering = ['orden', 'nombre']

    def __str__(self):
        return self.ruta

    def ancestros(self):
        """Del más lejano al padre directo."""
        cadena = []
        nodo = self.padre
        while nodo is not None:
            cadena.append(nodo)
            nodo = nodo.padre
        return cadena[::-1]

    @property
    def ruta(self):
        return SEPARADOR_RUTA.join([n.nombre for n in self.ancestros()] + [self.nombre])

    @classmethod
    def en_orden_de_arbol(cls):
        """[(id, ruta)] de todos los nodos: cada padre seguido de sus hijas. Una sola consulta."""
        hijas = defaultdict(list)
        for nodo in cls.objects.only('pk', 'nombre', 'padre_id', 'orden'):
            hijas[nodo.padre_id].append(nodo)
        resultado = []

        def recorrer(padre_id, prefijo):
            for nodo in hijas[padre_id]:
                ruta = f'{prefijo}{nodo.nombre}'
                resultado.append((nodo.pk, ruta))
                recorrer(nodo.pk, f'{ruta}{SEPARADOR_RUTA}')

        recorrer(None, '')
        return resultado

    @classmethod
    def con_descendientes(cls, pk):
        """El id dado y los de todos los nodos que están dentro de él."""
        hijas = defaultdict(list)
        for nodo_id, padre_id in cls.objects.values_list('pk', 'padre_id'):
            hijas[padre_id].append(nodo_id)
        ids, pendientes = set(), [pk]
        while pendientes:
            actual = pendientes.pop()
            if actual not in ids:
                ids.add(actual)
                pendientes.extend(hijas[actual])
        return ids

    def clean(self):
        super().clean()
        # Un nodo no puede quedar dentro de sí mismo ni de uno de sus descendientes.
        if self.pk and self.padre_id:
            nodo = self.padre
            while nodo is not None:
                if nodo.pk == self.pk:
                    raise ValidationError({'padre': 'No puede quedar dentro de sí misma.'})
                nodo = nodo.padre


def _nombre_unico_entre_hermanas(modelo):
    # nulls_distinct=False: tampoco se repite un nombre en el primer nivel (padre vacío).
    return models.UniqueConstraint(
        fields=['padre', 'nombre'],
        nulls_distinct=False,
        name=f'{modelo}_nombre_unico_entre_hermanas',
        violation_error_message='Ya existe una con ese nombre en el mismo lugar.',
    )


class Categoria(Jerarquia):
    class Meta(Jerarquia.Meta):
        verbose_name = 'categoría'
        verbose_name_plural = 'categorías'
        constraints = [_nombre_unico_entre_hermanas('categoria')]


class Ubicacion(Jerarquia):
    descripcion = models.CharField(
        'descripción', max_length=200, blank=True, help_text='Cómo reconocerla: color, rótulo.'
    )
    # D-067: la que se marcó con la estrella; sin marcar, la primera (archivos.foto_de_lista).
    foto = models.ForeignKey(
        'archivos.Adjunto',
        verbose_name='foto principal',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='+',
    )

    class Meta(Jerarquia.Meta):
        verbose_name = 'ubicación'
        verbose_name_plural = 'ubicaciones'
        constraints = [_nombre_unico_entre_hermanas('ubicacion')]

    def get_absolute_url(self):
        """Su página para editarla, con sus fotos (D-054, D-060), en el inventario (R2, D-083)."""
        return reverse('inventario:ubicacion', args=[self.pk])

    def clean(self):
        super().clean()
        if self.foto_id and (self.foto.ubicacion_id != self.pk or not self.foto.es_imagen):
            raise ValidationError({'foto': 'Debe ser una foto de esta ubicación.'})

    def url_contenido(self):
        """Lo que hay en ella, con lo de adentro: el inventario filtrado (D-070)."""
        return f'{reverse("inventario:lista")}?ubicacion={self.pk}'

    def migas(self):
        """Ruta de navegación hasta esta ubicación, para sus adjuntos: [(texto, url)]. Desde la
        pestaña Ubicaciones del inventario (iteración 12, paso 9)."""
        return [
            ('Inventario', reverse('inventario:lista')),
            ('Ubicaciones', reverse('inventario:ubicaciones')),
            (self.nombre, self.get_absolute_url()),
        ]


class EstadoExistencia(models.TextChoices):
    NUEVO = 'nuevo', 'Nuevo'
    USADO = 'usado', 'Usado'
    DANADO = 'danado', 'Dañado'
    REPUESTO = 'repuesto', 'Para repuesto'


# D-015: lo que cuenta como disponible.
ESTADOS_DISPONIBLES = (EstadoExistencia.NUEVO, EstadoExistencia.USADO)


def suma(consulta, campo='cantidad'):
    """La suma de `campo` en `consulta` (con `componente`) para cada componente, como
    subconsulta: con joins, las existencias y los materiales se multiplicarían entre sí."""
    return Coalesce(
        Subquery(
            consulta.filter(componente=OuterRef('pk'))
            .order_by()
            .values('componente')
            .annotate(s=Sum(campo))
            .values('s'),
            output_field=IntegerField(),
        ),
        0,
    )


class ComponenteQuerySet(models.QuerySet):
    def activos(self):
        return self.filter(activo=True)

    def con_cantidades(self):
        """Agrega `total` (todas las existencias), `en_buen_estado` (nuevas y usadas, D-015),
        `asignado` (reservado en proyectos no abandonados) y `disponible` = en buen estado −
        asignado (D-022).

        Cada suma es una subconsulta aparte: con joins, las existencias y los materiales se
        multiplicarían entre sí y las sumas saldrían infladas.
        """
        # Import local: proyectos depende de inventario, no al revés.
        from proyectos.models import ESTADOS_QUE_NO_RESERVAN, Material, Situacion

        existencias = Existencia.objects.all()
        asignados = Material.objects.filter(situacion=Situacion.ASIGNADO).exclude(
            proyecto__estado__in=ESTADOS_QUE_NO_RESERVAN
        )
        return self.annotate(
            total=suma(existencias),
            en_buen_estado=suma(existencias.filter(estado__in=ESTADOS_DISPONIBLES)),
            asignado=suma(asignados),
        ).annotate(disponible=F('en_buen_estado') - F('asignado'))

    def con_foto(self):
        """Agrega `foto_lista_id` (D-057): la foto elegida o, si no hay, la primera de sus
        imágenes en el orden de su ficha. Solo las que tienen miniatura."""
        from archivos.models import foto_de_lista  # archivos depende de inventario, no al revés

        return self.annotate(foto_lista_id=foto_de_lista('componente', 'foto_id'))


class Componente(ModeloBase):
    """Ficha de catálogo: un tipo de pieza, no una unidad física (PRD §4)."""

    @property
    def quedan_pocos(self):
        """INV-7: hay menos disponibles que el mínimo. Pide `con_cantidades()`."""
        return self.cantidad_minima is not None and self.disponible < self.cantidad_minima

    nombre = models.CharField('nombre', max_length=120)
    categoria = models.ForeignKey(
        Categoria, verbose_name='categoría', on_delete=models.PROTECT, related_name='componentes'
    )
    fabricante = models.CharField('fabricante', max_length=80, blank=True)
    modelo = models.CharField(
        'modelo o número de parte', max_length=80, blank=True, help_text='Ej.: ESP32-C3, BME280.'
    )
    resumen = models.CharField(
        'resumen', max_length=200, blank=True, help_text='Una línea: qué es y para qué sirve.'
    )
    explicacion = models.TextField(
        'explicación',
        blank=True,
        help_text='En Markdown: cómo funciona, cómo se conecta, cuidados.',
    )
    notas = models.TextField(
        'notas personales', blank=True, help_text='Lo aprendido usándolo. En Markdown.'
    )
    etiquetas = models.ManyToManyField(
        'core.Etiqueta', verbose_name='etiquetas', blank=True, related_name='componentes'
    )  # CAT-4, D-038
    # DOC-8, D-046: documentos que subió otro componente y este también usa (sin copiarlos).
    documentos_compartidos = models.ManyToManyField(
        'archivos.Adjunto',
        verbose_name='documentos de otros componentes',
        blank=True,
        related_name='compartido_con',
    )
    activo = models.BooleanField(
        'activo', default=True, help_text='Desmarcar para ocultarlo sin perder su historial.'
    )
    cantidad_minima = models.PositiveIntegerField(
        'cantidad mínima',
        null=True,
        blank=True,
        help_text='Si quedan menos disponibles, entra a la lista de compras. Vacío: sin mínimo.',
    )
    # D-057: la que se ve en la lista del inventario; sin elegir, la primera (con_foto()). Si
    # se quita la foto, vuelve a ser la primera.
    foto = models.ForeignKey(
        'archivos.Adjunto',
        verbose_name='foto representativa',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )

    objects = ComponenteQuerySet.as_manager()

    class Meta:
        verbose_name = 'componente'
        verbose_name_plural = 'componentes'
        ordering = ['nombre']

    def __str__(self):
        return f'{self.nombre} ({self.modelo})' if self.modelo else self.nombre

    def get_absolute_url(self):
        # También da al admin su botón "Ver en el sitio".
        return reverse('inventario:componente', args=[self.pk])

    def migas(self):
        """Ruta de navegación hasta este componente: [(texto, url)]."""
        return [('Inventario', reverse('inventario:lista')), (self.nombre, self.get_absolute_url())]

    def fotos_elegibles(self):
        """Las fotos que puede tener en la lista: las suyas y, desde la iteración 12 (D-065),
        las de otros componentes que usa y las de las ubicaciones donde está. Con miniatura; las
        suyas primero, luego las de otros y al final las de sus ubicaciones."""
        from archivos.models import fotos  # archivos depende de inventario, no al revés

        Adjunto = self._meta.get_field('foto').related_model
        if not self.pk:
            return Adjunto.objects.none()
        de_ubicaciones = Ubicacion.objects.filter(existencias__componente=self)
        usadas = self.documentos_compartidos.through.objects.filter(componente=self)
        origen = models.Case(
            models.When(componente=self, then=0),
            models.When(ubicacion__isnull=True, then=1),
            default=2,
        )
        return fotos(
            Adjunto.objects.filter(
                models.Q(componente=self)
                | models.Q(pk__in=usadas.values('adjunto'))
                | models.Q(ubicacion__in=de_ubicaciones)
            ).select_related('componente', 'ubicacion')
        ).order_by(origen, *Adjunto._meta.ordering, 'pk')

    def clean(self):
        super().clean()
        if self.foto_id and not self.fotos_elegibles().filter(pk=self.foto_id).exists():
            raise ValidationError(
                {
                    'foto': 'Debe ser una foto suya, de otro componente que usa o de una '
                    'ubicación donde está.'
                }
            )


class Especificacion(ModeloBase):
    componente = models.ForeignKey(
        Componente, on_delete=models.CASCADE, related_name='especificaciones'
    )
    nombre = models.CharField('nombre', max_length=60, help_text='Ej.: Voltaje de operación.')
    valor = models.CharField('valor', max_length=60, help_text='Ej.: 3,3.')
    unidad = models.CharField('unidad', max_length=20, blank=True, help_text='Ej.: V.')
    orden = models.PositiveSmallIntegerField('orden', default=0)

    class Meta:
        verbose_name = 'especificación'
        verbose_name_plural = 'especificaciones'
        ordering = ['orden', 'nombre']

    def __str__(self):
        return f'{self.nombre}: {self.valor} {self.unidad}'.strip()


class Enlace(ModeloBase):
    componente = models.ForeignKey(Componente, on_delete=models.CASCADE, related_name='enlaces')
    titulo = models.CharField('título', max_length=120, help_text='Ej.: Datasheet oficial.')
    url = CampoURL('dirección')

    class Meta:
        verbose_name = 'enlace'
        verbose_name_plural = 'enlaces'
        ordering = ['titulo']

    def __str__(self):
        return self.titulo


class Equivalencia(ModeloBase):
    """CAT-8, D-044: dos componentes que se reemplazan entre sí (un clon y su original). Vale en
    ambos sentidos y sin cadenas: A≈B y B≈C no hace A≈C. El par se guarda una vez, con el menor
    `pk` primero (inventario.equivalentes lo ordena)."""

    componente_a = models.ForeignKey(Componente, on_delete=models.CASCADE, related_name='+')
    componente_b = models.ForeignKey(Componente, on_delete=models.CASCADE, related_name='+')
    nota = models.CharField(
        'nota', max_length=120, blank=True, help_text='Ej.: mismo pinout; solo a 3,3 V.'
    )

    class Meta:
        verbose_name = 'equivalencia'
        verbose_name_plural = 'equivalencias'
        constraints = [
            models.CheckConstraint(
                condition=models.Q(componente_a__lt=models.F('componente_b')),
                name='equivalencia_ordenada',
                violation_error_message='Un componente no es equivalente de sí mismo.',
            ),
            models.UniqueConstraint(
                fields=['componente_a', 'componente_b'],
                name='equivalencia_unica',
                violation_error_message='Ya están marcados como equivalentes.',
            ),
        ]

    def __str__(self):
        return f'{self.componente_a} ≈ {self.componente_b}'


class Existencia(ModeloBase):
    """Cuántas unidades de un componente hay en una ubicación y en qué estado (D-001)."""

    componente = models.ForeignKey(Componente, on_delete=models.PROTECT, related_name='existencias')
    ubicacion = models.ForeignKey(
        Ubicacion, verbose_name='ubicación', on_delete=models.PROTECT, related_name='existencias'
    )
    estado = models.CharField(
        'estado', max_length=10, choices=EstadoExistencia, default=EstadoExistencia.NUEVO
    )
    cantidad = models.PositiveIntegerField('cantidad')
    nota = models.CharField('nota', max_length=200, blank=True)

    class Meta:
        verbose_name = 'existencia'
        verbose_name_plural = 'existencias'
        ordering = ['ubicacion__orden', 'ubicacion__nombre', 'estado']
        constraints = [
            models.UniqueConstraint(
                fields=['componente', 'ubicacion', 'estado'],
                name='existencia_unica_por_ubicacion_y_estado',
                violation_error_message=(
                    'Ya hay una existencia de este componente en esa ubicación y estado: '
                    'cambie su cantidad.'
                ),
            )
        ]

    def __str__(self):
        return f'{self.cantidad} × {self.componente} en {self.ubicacion}'

    @property
    def donde(self):
        """«Estante A › Caja 1: 3 (dañado)», como en el CSV del inventario."""
        return f'{self.ubicacion.ruta}: {self.cuantos}'

    @property
    def cuantos(self):
        """«3 (dañado)»; sin el estado si es nuevo. En la lista va tras la ubicación enlazada."""
        if self.estado == EstadoExistencia.NUEVO:
            return str(self.cantidad)
        return f'{self.cantidad} ({self.get_estado_display().lower()})'


class MotivoAjuste(models.TextChoices):
    """INV-5, D-037: por qué cambió una cantidad. «Instalado» lo pone solo la instalación de un
    material (D-022); los demás se eligen al ajustar a mano."""

    PERDIDO = 'perdido', 'Se perdió'
    ROTO = 'roto', 'Se quemó o rompió'
    REGALADO = 'regalado', 'Se regaló o prestó'
    USADO = 'usado', 'Se usó fuera de un proyecto'
    CONTEO = 'conteo', 'Conteo corregido'
    INSTALADO = 'instalado', 'Instalado en un proyecto'
    OTRO = 'otro', 'Otro'


# Estos motivos solo sacan unidades; el conteo y «otro» pueden sumar o restar.
MOTIVOS_QUE_SACAN = (
    MotivoAjuste.PERDIDO,
    MotivoAjuste.ROTO,
    MotivoAjuste.REGALADO,
    MotivoAjuste.USADO,
    MotivoAjuste.INSTALADO,
)


class AjusteInventario(ModeloBase):
    """INV-5: un cambio de cantidad con su motivo, a mano (inventario/servicios.py) o al
    instalar un material en un proyecto (D-022); la fecha es `creado`."""

    componente = models.ForeignKey(Componente, on_delete=models.PROTECT, related_name='ajustes')
    ubicacion = models.ForeignKey(
        Ubicacion, verbose_name='ubicación', on_delete=models.PROTECT, related_name='ajustes'
    )
    estado = models.CharField('estado', max_length=10, choices=EstadoExistencia)
    diferencia = models.IntegerField('diferencia', help_text='Negativa si salieron unidades.')
    motivo = models.CharField('motivo', max_length=10, choices=MotivoAjuste)
    nota = models.CharField('nota', max_length=200, blank=True)
    material = models.ForeignKey(
        'proyectos.Material',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='ajustes',
    )

    class Meta:
        verbose_name = 'ajuste de inventario'
        verbose_name_plural = 'ajustes de inventario'
        ordering = ['-creado']
        constraints = [
            models.CheckConstraint(condition=~models.Q(diferencia=0), name='ajuste_con_diferencia')
        ]

    def __str__(self):
        return f'{self.diferencia:+} × {self.componente} ({self.get_motivo_display()})'
