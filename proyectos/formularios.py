"""Formularios del proyecto (PRY-1, PRY-2, D-023, D-025) y de su bitácora (BIT-1…3, BIT-9)."""

from django import forms
from django.db import transaction
from django.db.models import Max, Q, Sum
from django.forms import BaseInlineFormSet
from django.utils import timezone

from archivos.formularios import RevisaArchivo
from archivos.models import Adjunto, TipoAdjunto
from archivos.revision import IMAGEN
from archivos.servicios import crear_adjunto
from core.filas import Seccion, filas
from core.formularios import ConEtiquetas, EstiloBootstrap, buscable
from inventario.formularios import elegir_componente
from inventario.models import Componente
from proyectos.models import (
    ESTADOS_QUE_NO_RESERVAN,
    EntradaBitacora,
    Material,
    Objetivo,
    Proyecto,
    Situacion,
    Tarea,
)


class FormularioProyecto(EstiloBootstrap, ConEtiquetas, forms.ModelForm):
    ayuda_etiquetas = 'Separadas por comas, por ejemplo: riego, wifi, bajo consumo.'

    class Meta:
        model = Proyecto
        fields = ['nombre', 'resumen', 'estado', 'repositorio', 'descripcion', 'portada']
        widgets = {'descripcion': forms.Textarea(attrs={'rows': 10})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['estado'].help_text = 'Sin plazos: solo se registra cuándo cambia.'
        if self.instance.pk:
            portada = self.fields['portada']
            portada.queryset = self.instance.adjuntos.filter(forma=IMAGEN).order_by('titulo')
            portada.empty_label = 'Sin portada'
            portada.label_from_instance = lambda a: a.titulo
            portada.help_text = 'Una de las fotos del proyecto (pestaña «Archivos»).'
            if not portada.queryset.exists():
                del self.fields['portada']
        else:
            del self.fields['portada']  # Un proyecto nuevo todavía no tiene fotos


class FormularioPublicacion(EstiloBootstrap, forms.ModelForm):
    """BLG-5, D-047: la URL del artículo publicado y su fecha. Ambas vacías: sin publicar."""

    class Meta:
        model = Proyecto
        fields = ['url_publicacion', 'fecha_publicacion']
        widgets = {'fecha_publicacion': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d')}

    def clean(self):
        datos = super().clean()
        url, fecha = datos.get('url_publicacion'), datos.get('fecha_publicacion')
        if fecha and not url and 'url_publicacion' not in self.errors:
            self.add_error('url_publicacion', 'Falta la dirección del artículo.')
        elif url and not fecha and 'fecha_publicacion' not in self.errors:
            datos['fecha_publicacion'] = timezone.localdate()
        return datos


class FormularioDuplicar(EstiloBootstrap, forms.Form):
    """PRY-10: el nombre de la copia (los nombres de proyecto son únicos)."""

    nombre = forms.CharField(label='Nombre del proyecto nuevo', max_length=120)

    def clean_nombre(self):
        nombre = ' '.join(self.cleaned_data['nombre'].split())
        if Proyecto.objects.filter(nombre__iexact=nombre).exists():
            raise forms.ValidationError('Ya hay un proyecto con ese nombre.')
        return nombre


# --- Objetivos y tareas (PRY-3, PRY-4), con core/filas.py ---


class ConOrden:
    """El orden es opcional: una fila nueva sin orden va al final de las del proyecto."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        orden = self.fields['orden']
        orden.required = False
        orden.widget.attrs['min'] = 0
        if not self.instance.pk:
            self.initial['orden'] = None  # Vacío, no el 0 del modelo: así va al final

    def save(self, commit=True):
        if self.instance.orden is None:
            hermanos = type(self.instance).objects.filter(proyecto=self.instance.proyecto)
            ultimo = hermanos.aggregate(m=Max('orden'))['m']
            self.instance.orden = 0 if ultimo is None else ultimo + 1
        return super().save(commit=commit)


class FormularioObjetivo(ConOrden, EstiloBootstrap, forms.ModelForm):
    class Meta:
        model = Objetivo
        fields = ['texto', 'estado', 'orden', 'nota_resultado']
        widgets = {'nota_resultado': forms.Textarea(attrs={'rows': 2})}


class FormularioTarea(ConOrden, EstiloBootstrap, forms.ModelForm):
    class Meta:
        model = Tarea
        fields = ['titulo', 'objetivo', 'estado', 'orden', 'detalle']
        widgets = {'detalle': forms.Textarea(attrs={'rows': 2})}


class FilasDeTareas(BaseInlineFormSet):
    """El objetivo se elige entre los del proyecto, con una sola consulta para todas las filas."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        objetivos = self.instance.objetivos.all() if self.instance.pk else Objetivo.objects.none()
        self.opciones = [('', 'Sin objetivo')] + [(o.pk, o.texto) for o in objetivos]

    def _construct_form(self, i, **kwargs):
        formulario = super()._construct_form(i, **kwargs)
        campo = formulario.fields['objetivo']
        campo.queryset = Objetivo.objects.filter(proyecto=self.instance)
        campo.choices = self.opciones
        return formulario

    @property
    def empty_form(self):
        formulario = super().empty_form
        formulario.fields['objetivo'].choices = self.opciones
        return formulario


class FormularioSoloProyecto(forms.ModelForm):
    """Sin campos: la página edita solo filas, y core.filas.guardar() necesita una ficha.
    Guardarla actualiza `modificado`, así el proyecto sube en la lista."""

    class Meta:
        model = Proyecto
        fields = []


AYUDA_ORDEN = 'El orden es opcional: las de menor número van primero; sin número, al final.'

OBJETIVOS = Seccion(
    'objetivos',
    'Objetivos',
    'Objetivo',
    'Qué tiene que lograr el proyecto. Al cumplirlo o descartarlo, anote cómo resultó. '
    f'{AYUDA_ORDEN}',
    filas(Proyecto, Objetivo, FormularioObjetivo, extra=2),
    columnas='col-12 col-md-6 col-lg-3',
)
TAREAS = Seccion(
    'tareas',
    'Tareas',
    'Tarea',
    'Lo que hay que hacer, ligado o no a un objetivo. Para ligarla a un objetivo nuevo, use '
    f'«Guardar y seguir editando» primero. {AYUDA_ORDEN}',
    filas(Proyecto, Tarea, FormularioTarea, extra=3, formset=FilasDeTareas),
    columnas='col-12 col-md-6 col-lg-3',
)


# --- Materiales (PRY-5, D-022) ---

SITUACIONES_EDITABLES = [
    (v, n) for v, n in Situacion.choices if v != Situacion.INSTALADO
]  # Instalar descuenta del inventario: tiene su propia pantalla


class FormularioMaterial(EstiloBootstrap, forms.ModelForm):
    class Meta:
        model = Material
        fields = ['componente', 'cantidad', 'situacion', 'rol', 'nota']
        widgets = {'cantidad': forms.NumberInput(attrs={'min': '1'})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['situacion'].choices = SITUACIONES_EDITABLES


class FilasDeMateriales(BaseInlineFormSet):
    """Materiales no instalados. Los componentes se consultan una vez para todas las filas, y
    asignar se limita a lo que hay para este proyecto (D-022)."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault('queryset', Material.objects.exclude(situacion=Situacion.INSTALADO))
        super().__init__(*args, **kwargs)
        campo = forms.ModelChoiceField(queryset=Componente.objects.none())
        ya_usados = (
            list(self.instance.materiales.values_list('componente', flat=True))
            if self.instance.pk
            else []
        )
        elegir_componente(campo, incluir=ya_usados)
        self.componentes = campo.queryset
        self.opciones = list(campo.choices)

    def _construct_form(self, i, **kwargs):
        formulario = super()._construct_form(i, **kwargs)
        self._preparar(formulario)
        return formulario

    @property
    def empty_form(self):
        formulario = super().empty_form
        self._preparar(formulario)
        return formulario

    def _preparar(self, formulario):
        campo = formulario.fields['componente']
        campo.queryset = self.componentes
        campo.choices = self.opciones
        buscable(campo)

    def clean(self):
        super().clean()
        pedidas = {}  # componente: [(formulario, cantidad)] de las filas asignadas
        for f in self.forms:
            datos = getattr(f, 'cleaned_data', None)
            if not datos or datos.get('DELETE') or datos.get('situacion') != Situacion.ASIGNADO:
                continue
            if datos.get('componente') and datos.get('cantidad'):
                pedidas.setdefault(datos['componente'], []).append((f, datos['cantidad']))
        if not pedidas:
            return
        cantidades = Componente.objects.con_cantidades().in_bulk([c.pk for c in pedidas])
        propias = {}
        if self.instance.pk and self.instance.estado not in ESTADOS_QUE_NO_RESERVAN:
            # Lo que este proyecto ya tenía reservado vuelve a contar para él.
            propias = dict(
                self.instance.materiales.filter(situacion=Situacion.ASIGNADO)
                .values('componente')
                .annotate(s=Sum('cantidad'))
                .values_list('componente', 's')
            )
        for componente, filas_asignadas in pedidas.items():
            alcanza = cantidades[componente.pk].disponible + propias.get(componente.pk, 0)
            total = sum(n for _, n in filas_asignadas)
            if total > alcanza:
                mensaje = (
                    f'No alcanza para asignar {total}: hay {max(alcanza, 0)} disponibles para '
                    'este proyecto. Déjelo como «considerado» y aparecerá en lo que falta.'
                )
                for f, _ in filas_asignadas:
                    f.add_error('situacion', mensaje)


MATERIALES = Seccion(
    'materiales',
    'Materiales',
    'Material',
    'Qué componentes usa el proyecto. «Considerado»: se piensa usar, no toca el inventario. '
    '«Asignado»: se reserva y deja de estar disponible para otros proyectos. Para instalarlo '
    '(se descuenta del inventario) use «Instalar» en la pestaña Materiales.',
    filas(Proyecto, Material, FormularioMaterial, extra=3, formset=FilasDeMateriales),
    columnas='col-12 col-md-6 col-lg-4',
)


class FormularioInstalar(forms.Form):
    """De dónde salen las piezas: una existencia en buen estado con suficientes unidades."""

    existencia = forms.TypedChoiceField(
        label='Se sacan de',
        coerce=int,
        widget=forms.RadioSelect,
        error_messages={
            'required': 'Elija de dónde se sacan.',
            'invalid_choice': 'Elija una de las ubicaciones de la lista.',
        },
    )

    def __init__(self, *args, material, existencias, **kwargs):
        super().__init__(*args, **kwargs)
        alcanzan = sorted(
            (e for e in existencias if e.cantidad >= material.cantidad), key=lambda e: -e.cantidad
        )
        campo = self.fields['existencia']
        campo.choices = [
            (e.pk, f'{e.ubicacion.ruta} · {e.get_estado_display().lower()} · hay {e.cantidad}')
            for e in alcanzan
        ]
        if alcanzan:
            campo.initial = alcanzan[0].pk  # Se propone donde hay más


# --- Bitácora ---

FECHA_Y_HORA = forms.DateTimeInput(attrs={'type': 'datetime-local'}, format='%Y-%m-%dT%H:%M')
LARGO_TITULO_ADJUNTO = Adjunto._meta.get_field('titulo').max_length


CITAS = ('componentes', 'objetivos', 'tareas')  # BIT-4, D-040


class FormularioEntrada(EstiloBootstrap, forms.ModelForm):
    """La entrada completa. Síntoma, causa y solución solo valen en los errores (el modelo lo
    revisa en clean). Las citas solo ofrecen lo del mismo proyecto: lo demás no se acepta."""

    class Meta:
        model = EntradaBitacora
        fields = [
            'fecha', 'tipo', 'titulo', 'texto', 'sintoma', 'causa', 'solucion', 'publicable',
            *CITAS,
        ]  # fmt: skip
        widgets = {
            'fecha': FECHA_Y_HORA,
            'texto': forms.Textarea(attrs={'rows': 8}),
            'sintoma': forms.Textarea(attrs={'rows': 3}),
            'causa': forms.Textarea(attrs={'rows': 3}),
            'solucion': forms.Textarea(attrs={'rows': 3}),
            **{campo: forms.CheckboxSelectMultiple for campo in CITAS},
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        proyecto = self.instance.proyecto
        # Los componentes de sus materiales y los ya citados (aunque ya no sean materiales).
        citados = self.instance.componentes.all() if self.instance.pk else Componente.objects.none()
        opciones = {
            'componentes': Componente.objects.filter(
                Q(materiales__proyecto=proyecto) | Q(pk__in=citados.values('pk'))
            )
            .distinct()
            .order_by('nombre'),
            'objetivos': proyecto.objetivos.all(),
            'tareas': proyecto.tareas.all(),
        }
        for campo, consulta in opciones.items():
            if consulta.exists():
                self.fields[campo].queryset = consulta
            else:
                del self.fields[campo]  # Nada que citar: no se muestra
        if 'componentes' in self.fields:
            self.fields['componentes'].label_from_instance = lambda c: c.nombre


class FormularioEntradaRapida(RevisaArchivo, EstiloBootstrap, forms.ModelForm):
    """BIT-9: tipo, texto y, si se quiere, una foto; desde el celular, en un solo envío."""

    archivo = forms.FileField(
        label='Foto',
        required=False,
        help_text='Opcional. Puede sacarla con la cámara del celular.',
        # Sin capture: el celular ofrece la cámara o la galería (D-018).
        # data-soltar vacío: se puede arrastrar a la página, sin título que llenar.
        widget=forms.FileInput(attrs={'accept': 'image/*', 'data-soltar': ''}),
    )
    texto_alternativo = forms.CharField(
        label='Qué muestra la foto',
        required=False,
        max_length=Adjunto._meta.get_field('texto_alternativo').max_length,
        help_text='Obligatorio si sube una foto: para quien no la ve.',
    )

    class Meta:
        model = EntradaBitacora
        fields = ['tipo', 'texto']
        widgets = {'texto': forms.Textarea(attrs={'rows': 4})}

    def clean_archivo(self):
        archivo = super().clean_archivo()
        if self.revisado is not None and self.revisado.forma != IMAGEN:
            self.revisado = None
            raise forms.ValidationError(
                'Aquí solo van fotos. Los demás archivos se agregan desde la página de la entrada.'
            )
        return archivo

    def clean(self):
        datos = super().clean()
        # ACC-3: toda imagen necesita su texto alternativo.
        if self.revisado is not None and not datos.get('texto_alternativo'):
            self.add_error(
                'texto_alternativo',
                'Las fotos necesitan un texto alternativo: describa qué muestra.',
            )
        return datos

    def save(self):
        """La entrada y su foto, todo o nada. Lanza ValidationError si la foto no se guarda."""
        with transaction.atomic():
            entrada = super().save()
            if self.revisado is not None:
                crear_adjunto(
                    self.cleaned_data['archivo'],
                    revisado=self.revisado,
                    entrada=entrada,
                    titulo=str(entrada)[:LARGO_TITULO_ADJUNTO],
                    tipo=TipoAdjunto.FOTO,
                    texto_alternativo=self.cleaned_data['texto_alternativo'],
                    publicable=True,  # D-058; sale en el artículo solo si la entrada es publicable
                )
        return entrada
