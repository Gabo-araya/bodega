"""Iteración 0: esqueleto, seguridad y reglas del proyecto."""

import hashlib
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
from auditlog.models import LogEntry
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from core.menu import SECCIONES

pytestmark = pytest.mark.django_db

RAIZ = Path(__file__).resolve().parent.parent


# --- Sesión obligatoria y vistas públicas ---


def test_inicio_exige_sesion(client):
    respuesta = client.get('/')
    assert respuesta.status_code == 302
    assert respuesta['Location'] == '/entrar/?next=/'


def test_salud_es_publica_y_sin_cache(client):
    respuesta = client.get('/salud/')
    assert respuesta.status_code == 200
    assert respuesta.json() == {'estado': 'ok'}
    assert 'no-cache' in respuesta['Cache-Control']


def test_salud_solo_get(client):
    assert client.post('/salud/').status_code == 405


@pytest.mark.parametrize('seccion', SECCIONES, ids=lambda s: s.nombre)
def test_todas_las_secciones_del_menu_responden(cliente_admin, seccion):
    assert cliente_admin.get(seccion.url).status_code == 200


# Desde la iteración 4 ya no quedan secciones provisionales: se revisan todas.
@pytest.mark.parametrize('seccion', SECCIONES, ids=lambda s: s.nombre)
def test_secciones_exigen_sesion(client, seccion):
    assert client.get(seccion.url).status_code == 302


def test_menu_marca_la_pagina_actual(cliente_admin):
    html = cliente_admin.get('/inventario/').content.decode()
    actual = re.findall(r'<a class="nav-link active" href="([^"]+)"[^>]*aria-current="page"', html)
    # Ancho y celular (D-035), y la pestaña «Componentes» de Inventario (D-052).
    assert actual == ['/inventario/'] * 3
    assert 'Menú: Inventario' in html


def test_menu_sin_admin_para_quien_no_es_staff(client, django_user_model):
    usuario = django_user_model.objects.create_user('otro', password='clave-de-prueba-larga')
    client.force_login(usuario)
    assert 'href="/admin/"' not in client.get('/').content.decode()


# --- Login y logout ---


def test_login_entra_y_redirige_al_inicio(client, admin):
    respuesta = client.post('/entrar/', {'username': 'admin', 'password': 'clave-de-prueba-larga'})
    assert respuesta.status_code == 302
    assert respuesta['Location'] == '/'


def test_login_fallido_muestra_errores_accesibles(client, admin):
    respuesta = client.post('/entrar/', {'username': 'admin', 'password': 'equivocada'})
    html = respuesta.content.decode()
    assert respuesta.status_code == 200
    assert 'role="alert"' in html
    assert 'Hay errores en el formulario' in html


def test_login_con_campo_vacio_liga_el_error_al_campo(client):
    html = client.post('/entrar/', {'username': '', 'password': ''}).content.decode()
    assert 'aria-describedby="id_username_errores"' in html
    assert 'id="id_username_errores"' in html
    assert 'aria-invalid="true"' in html


def test_logout_solo_por_post(cliente_admin):
    assert cliente_admin.get('/salir/').status_code == 405
    respuesta = cliente_admin.post('/salir/')
    assert respuesta.status_code == 302
    assert cliente_admin.get('/').status_code == 302  # La sesión terminó


def test_admin_login_lleva_al_login_propio(client):
    respuesta = client.get('/admin/login/?next=/admin/')
    assert respuesta['Location'] == '/entrar/?next=%2Fadmin%2F'


def test_admin_login_descarta_next_externo(client):
    respuesta = client.get('/admin/login/?next=https://ejemplo.cl/')
    assert respuesta['Location'] == '/entrar/'


def test_admin_sin_sesion_termina_en_login_propio(client):
    respuesta = client.get('/admin/', follow=True)
    assert respuesta.redirect_chain[-1][0].startswith('/entrar/')


# --- Fuerza bruta y contraseñas ---


def test_cinco_intentos_fallidos_bloquean(client, admin):
    for _ in range(5):
        client.post('/entrar/', {'username': 'admin', 'password': 'equivocada'})
    respuesta = client.post('/entrar/', {'username': 'admin', 'password': 'clave-de-prueba-larga'})
    assert respuesta.status_code == 429
    assert 'Acceso bloqueado' in respuesta.content.decode()


def test_contrasena_de_menos_de_12_caracteres_no_sirve():
    with pytest.raises(ValidationError):
        validate_password('Corta-123')


# --- Cabeceras y CSP ---


def test_csp_presente_y_estricta(cliente_admin):
    csp = cliente_admin.get('/')['Content-Security-Policy']
    assert "default-src 'self'" in csp
    assert "script-src 'self'" in csp
    assert "frame-ancestors 'none'" in csp
    assert 'unsafe-inline' not in csp
    assert 'unsafe-eval' not in csp


def test_cabeceras_de_seguridad(cliente_admin):
    respuesta = cliente_admin.get('/')
    assert respuesta['X-Frame-Options'] == 'DENY'
    assert respuesta['X-Content-Type-Options'] == 'nosniff'
    assert respuesta['Referrer-Policy'] == 'same-origin'


def test_cookie_de_sesion_httponly(client, admin):
    client.get('/entrar/')
    respuesta = client.post('/entrar/', {'username': 'admin', 'password': 'clave-de-prueba-larga'})
    assert respuesta.cookies['bodega_sesion']['httponly']


# --- Plantillas sin código en línea (la CSP lo bloquearía) ---

PLANTILLAS = sorted((RAIZ / 'templates').rglob('*.html'))
SCRIPT_EN_LINEA = re.compile(r'<script(?![^>]*\bsrc=)[^>]*>', re.IGNORECASE)
ESTILO_EN_LINEA = re.compile(r'<style\b|\sstyle\s*=', re.IGNORECASE)
EVENTO_EN_LINEA = re.compile(r'\son[a-z]+\s*=', re.IGNORECASE)


def test_hay_plantillas_que_revisar():
    assert len(PLANTILLAS) > 5


@pytest.mark.parametrize('plantilla', PLANTILLAS, ids=lambda p: str(p.relative_to(RAIZ)))
def test_plantilla_sin_codigo_en_linea(plantilla):
    texto = plantilla.read_text()
    assert not SCRIPT_EN_LINEA.search(texto), 'script en línea'
    assert not ESTILO_EN_LINEA.search(texto), 'estilo en línea'
    assert not EVENTO_EN_LINEA.search(texto), 'manejador de evento en línea'


# --- Páginas de error ---


def test_404_en_espanol_y_sin_detalles(cliente_admin):
    respuesta = cliente_admin.get('/no-existe/')
    html = respuesta.content.decode()
    assert respuesta.status_code == 404
    assert 'Página no encontrada' in html
    assert 'Traceback' not in html and 'urlpatterns' not in html


def test_500_se_dibuja_sin_contexto():
    from django.template.loader import render_to_string

    assert 'Error del servidor' in render_to_string('500.html')


# --- Auditoría ---


def test_auditoria_no_guarda_la_contrasena(admin):
    admin.set_password('otra-clave-de-prueba-larga')
    admin.first_name = 'Nombre'
    admin.save()
    for entrada in LogEntry.objects.get_for_object(admin):
        assert 'password' not in (entrada.changes or {})
        assert 'last_login' not in (entrada.changes or {})


# --- Configuración segura ---


def _arrancar_django(**variables):
    entorno = {**os.environ, 'DJANGO_SETTINGS_MODULE': 'core.settings', **variables}
    return subprocess.run(  # noqa: S603
        [sys.executable, '-c', 'import django; django.setup()'],
        cwd=RAIZ,
        env=entorno,
        capture_output=True,
        text=True,
        check=False,
    )


def test_no_arranca_con_clave_de_ejemplo():
    resultado = _arrancar_django(
        DJANGO_SECRET_KEY='cambiar-por-una-clave-larga-y-aleatoria' + 'x' * 20,
        DJANGO_DEBUG='False',
    )
    assert resultado.returncode != 0
    assert 'DJANGO_SECRET_KEY es de ejemplo' in resultado.stderr


def test_no_arranca_con_clave_corta():
    resultado = _arrancar_django(DJANGO_SECRET_KEY='corta', DJANGO_DEBUG='False')
    assert resultado.returncode != 0


# --- Bibliotecas verificadas (static/vendor y test_files/vendor) ---

CATALOGOS = [
    RAIZ / 'static' / 'vendor' / 'VERSIONES.md',
    RAIZ / 'test_files' / 'vendor' / 'VERSIONES.md',
]
FILA_HUELLA = re.compile(r'^\| `([^`]+)` \| `([0-9a-f]{64})` \|$', re.MULTILINE)


@pytest.mark.parametrize('catalogo', CATALOGOS, ids=lambda p: str(p.parent.relative_to(RAIZ)))
def test_archivos_de_vendor_coinciden_con_sus_huellas(catalogo):
    huellas = dict(FILA_HUELLA.findall(catalogo.read_text()))
    archivos = {
        str(p.relative_to(catalogo.parent))
        for p in catalogo.parent.rglob('*')
        if p.is_file() and p != catalogo
    }
    assert archivos == set(huellas), 'Hay archivos sin huella o huellas sin archivo'
    for ruta, huella in huellas.items():
        contenido = (catalogo.parent / ruta).read_bytes()
        assert hashlib.sha256(contenido).hexdigest() == huella, f'{ruta} cambió'
