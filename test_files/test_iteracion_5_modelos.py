"""Iteración 5, paso 1: la entrada de bitácora y sus adjuntos (BIT-1…3, BIT-5, BIT-7, D-028)."""

import io

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from PIL import Image

from archivos.models import DUENOS, Adjunto
from archivos.servicios import crear_adjunto
from proyectos.models import EntradaBitacora, Proyecto, TipoEntrada

pytestmark = pytest.mark.django_db


@pytest.fixture
def riego():
    return Proyecto.objects.create(nombre='Riego')


def foto():
    datos = io.BytesIO()
    Image.new('RGB', (20, 10), 'red').save(datos, format='PNG')
    return SimpleUploadedFile('f.png', datos.getvalue())


def test_valores_por_defecto(riego):
    e = EntradaBitacora.objects.create(proyecto=riego, texto='Soldé los pines.')
    assert (e.tipo, e.publicable) == ('avance', False)  # BIT-7: no publicable salvo que se diga
    assert e.fecha is not None


@pytest.mark.parametrize(
    'titulo, texto, esperado',
    [
        ('Primer riego', 'x', 'Primer riego'),
        ('', '\n\n## El relé no conmuta\n\nPorque…', 'El relé no conmuta'),
        ('', 'a' * 100, 'a' * 79 + '…'),
    ],
)
def test_resumen(riego, titulo, texto, esperado):
    assert str(EntradaBitacora(proyecto=riego, titulo=titulo, texto=texto)) == esperado


def test_sintoma_causa_y_solucion_solo_en_errores(riego):
    EntradaBitacora(
        proyecto=riego, tipo=TipoEntrada.ERROR, texto='x', sintoma='Se reinicia', causa='Caída'
    ).full_clean()
    with pytest.raises(ValidationError, match='tipo «Error»'):
        EntradaBitacora(proyecto=riego, tipo=TipoEntrada.ACIERTO, texto='x', causa='y').full_clean()


def test_texto_obligatorio(riego):
    with pytest.raises(ValidationError):
        EntradaBitacora(proyecto=riego, texto='').full_clean()


def test_cuarto_dueno_de_adjuntos(riego):
    e = EntradaBitacora.objects.create(proyecto=riego, texto='Montaje')
    adjunto = crear_adjunto(foto(), entrada=e, titulo='Montaje', texto_alternativo='Placa')
    assert adjunto.dueno == e
    assert 'entrada' in DUENOS
    # Exactamente uno: con dos dueños, la base lo rechaza.
    with pytest.raises(IntegrityError), transaction.atomic():
        Adjunto.objects.filter(pk=adjunto.pk).update(proyecto=riego)
    with pytest.raises(IntegrityError), transaction.atomic():
        Adjunto.objects.filter(pk=adjunto.pk).update(entrada=None)


def test_orden_mas_reciente_primero(riego):
    from datetime import timedelta

    from django.utils import timezone

    vieja = EntradaBitacora.objects.create(
        proyecto=riego, texto='Antes', fecha=timezone.now() - timedelta(days=2)
    )
    nueva = EntradaBitacora.objects.create(proyecto=riego, texto='Hoy')
    assert list(riego.bitacora.all()) == [nueva, vieja]


def test_admin(cliente_admin, riego):
    e = EntradaBitacora.objects.create(proyecto=riego, texto='Hoy', tipo='error', sintoma='x')
    for url in (
        '/admin/proyectos/entradabitacora/',
        f'/admin/proyectos/entradabitacora/{e.pk}/change/',
        '/admin/archivos/adjunto/',
    ):
        assert cliente_admin.get(url).status_code == 200, url
