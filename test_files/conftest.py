import pytest


@pytest.fixture(autouse=True)
def _ajustes_de_prueba(settings, tmp_path):
    # Los adjuntos de los tests van a una carpeta temporal, nunca a data/media.
    settings.MEDIA_ROOT = tmp_path / 'media'
    # Hash rápido: los tests crean usuarios a cada rato. Solo en tests.
    settings.PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']
    # Sin manifiesto: los tests no dependen de haber corrido collectstatic.
    settings.STORAGES = {
        **settings.STORAGES,
        'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
    }


@pytest.fixture
def admin(django_user_model):
    # D-013: los usuarios del sistema son superusuarios.
    return django_user_model.objects.create_superuser('admin', password='clave-de-prueba-larga')


@pytest.fixture
def cliente_admin(client, admin):
    # force_login: axes exige la petición en authenticate() y client.login() no la entrega.
    client.force_login(admin)
    return client


@pytest.fixture
def sin_ayuda(monkeypatch):
    """Sin temas de ayuda (D-068): para los tests que cuentan solo los resultados de la base."""
    from core import ayuda

    monkeypatch.setattr(ayuda, 'temas', lambda: ())
