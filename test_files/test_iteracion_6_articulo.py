"""Iteración 6, paso 2: el artículo de un proyecto y su vista previa (BLG-2, BLG-4)."""

import io
import re
from datetime import timedelta

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from PIL import Image

from archivos.servicios import crear_adjunto
from compras.models import LineaPedido, Pedido, Tienda
from inventario.models import Categoria, Componente
from proyectos import articulo as blog
from proyectos.models import EntradaBitacora, Material, Objetivo, Proyecto

pytestmark = pytest.mark.django_db


def foto():
    datos = io.BytesIO()
    Image.new('RGB', (20, 10), 'red').save(datos, format='PNG')
    return SimpleUploadedFile('f.png', datos.getvalue())


@pytest.fixture
def riego():
    p = Proyecto.objects.create(
        nombre='Riego', resumen='Riega solo', descripcion='# Idea\n\nUn **ESP32**.'
    )
    p.portada = crear_adjunto(
        foto(), proyecto=p, titulo='Portada', texto_alternativo='La placa', publicable=True
    )
    p.save()
    crear_adjunto(foto(), proyecto=p, titulo='Privada', texto_alternativo='Mesa desordenada')
    crear_adjunto(foto(), proyecto=p, titulo='Montaje', texto_alternativo='Caja', publicable=True)
    Objetivo.objects.create(
        proyecto=p,
        texto='Medir humedad',
        estado='cumplido',
        nota_resultado='Con un sensor capacitivo',
    )
    esp = Componente.objects.create(nombre='ESP32-C3', categoria=Categoria.objects.first())
    Material.objects.create(
        proyecto=p, componente=esp, cantidad=1, rol='Cerebro', nota='Comprar otro'
    )
    tienda = Tienda.objects.create(nombre='Tienda secreta')
    pedido = Pedido.objects.create(tienda=tienda)
    LineaPedido.objects.create(
        pedido=pedido,
        componente=esp,
        cantidad=1,
        precio_unitario=4321,
        url_producto='https://tienda.example/esp',
    )
    ahora = timezone.now()
    error = EntradaBitacora.objects.create(
        proyecto=p,
        tipo='error',
        titulo='Brownout',
        texto='Se reinicia',
        causa='La bomba',
        publicable=True,
        fecha=ahora - timedelta(days=2),
    )
    crear_adjunto(
        foto(), entrada=error, titulo='Osciloscopio', texto_alternativo='Caída', publicable=True
    )
    crear_adjunto(foto(), entrada=error, titulo='Borrosa', texto_alternativo='x')
    EntradaBitacora.objects.create(
        proyecto=p,
        tipo='avance',
        texto='Primer riego',
        publicable=True,
        fecha=ahora - timedelta(days=1),
    )
    EntradaBitacora.objects.create(
        proyecto=p, tipo='avance', texto='Antes', publicable=True, fecha=ahora - timedelta(days=3)
    )
    EntradaBitacora.objects.create(proyecto=p, tipo='nota', texto='Mi clave del WiFi es…')
    return p


def armar(p):
    return blog.armar(blog.consulta().get(pk=p.pk))


def test_solo_lo_publicable(riego):
    a = armar(riego)
    assert [t for t, _ in a.secciones] == ['Cómo avanzó', 'Lo que salió mal']  # Sin «Notas»
    avances = [str(e.entrada) for e in a.secciones[0][1]]
    assert avances == ['Antes', 'Primer riego']  # De la más antigua a la más nueva
    assert [i.titulo for i in a.secciones[1][1][0].imagenes] == ['Osciloscopio']
    assert a.portada.titulo == 'Portada'
    assert [i.titulo for i in a.galeria] == ['Montaje']  # Sin la portada ni la privada
    assert sorted(i.titulo for i in a.imagenes) == ['Montaje', 'Osciloscopio', 'Portada']
    assert (a.entradas_dentro, a.entradas_fuera, a.fotos_fuera) == (3, 1, 2)


def test_portada_no_publicable_queda_fuera(riego):
    riego.portada.publicable = False
    riego.portada.save()
    a = armar(riego)
    assert a.portada is None and a.portada_fuera


def test_nombre_de_imagen():
    from archivos.models import Adjunto

    assert blog.nombre_imagen(Adjunto(pk=7, titulo='Caída de tensión', extension='jpg')) == (
        'caida-de-tension-7.jpg'
    )
    assert blog.nombre_imagen(Adjunto(pk=8, titulo='¡!', extension='png')) == 'imagen-8.png'


def test_vista_previa(cliente_admin, riego):
    html = cliente_admin.get(f'/proyectos/{riego.pk}/articulo/').content.decode()
    assert 'aria-current="page">Artículo</a>' in html
    articulo = html[html.index('<article') : html.index('</article>')]
    for texto in ('Riega solo', 'Un <strong>ESP32</strong>', 'Cumplido:', 'Con un sensor',
                  'ESP32-C3', 'Cerebro', 'Brownout', '<strong>Causa:</strong> La bomba',
                  'alt="Caída"', 'alt="La placa"', 'alt="Caja"'):  # fmt: skip
        assert texto in articulo, texto
    for privado in ('Mi clave', 'Mesa desordenada', 'alt="x"', 'Comprar otro', '4321', '4.321',
                    'Tienda secreta', 'tienda.example'):  # fmt: skip
        assert privado not in html, privado
    # Títulos sin saltos: h1 (proyecto), h2 (oculto), h3 (artículo), h4 (secciones), h5…
    niveles = [int(n) for n in re.findall(r'<h([1-6])', html)]
    assert all(b - a <= 1 for a, b in zip(niveles, niveles[1:], strict=False))
    assert '1 no es publicable' in html  # Lo que quedó fuera, avisado


def test_vista_previa_vacia(cliente_admin):
    p = Proyecto.objects.create(nombre='Vacío')
    assert (
        'Todavía no hay qué publicar'
        in cliente_admin.get(f'/proyectos/{p.pk}/articulo/').content.decode()
    )


def test_consultas_acotadas(cliente_admin, riego, django_assert_max_num_queries):
    for i in range(5):
        e = EntradaBitacora.objects.create(proyecto=riego, texto=f'E{i}', publicable=True)
        crear_adjunto(foto(), entrada=e, titulo='F', texto_alternativo='F', publicable=True)
    with django_assert_max_num_queries(12):
        cliente_admin.get(f'/proyectos/{riego.pk}/articulo/')


def test_exige_sesion(client, riego):
    assert client.get(f'/proyectos/{riego.pk}/articulo/').status_code == 302
