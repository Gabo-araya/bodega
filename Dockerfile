FROM python:3.12-slim-trixie
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1

# Usuario sin privilegios con el UID/GID del equipo: los archivos de data/ quedan a su nombre.
ARG UID=1000
ARG GID=1000
RUN groupadd --gid "${GID}" app \
    && useradd --uid "${UID}" --gid app --no-create-home --shell /usr/sbin/nologin app

WORKDIR /app
# Primero solo las dependencias: Docker reutiliza esta capa mientras no cambien.
COPY requirements.txt .
# pip no se usa en ejecución y arrastra CVE: se quita después de instalar (informe de Trivy).
RUN pip install -r requirements.txt && pip uninstall -y pip
COPY --chown=app:app . .

# Estáticos dentro de la imagen, con valores de entorno solo para este paso.
RUN DJANGO_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(50))')" \
    DATABASE_URL="sqlite:////tmp/build.sqlite3" \
    python manage.py collectstatic --noinput

USER app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/salud/', timeout=4)"]
# --timeout 120: una subida de 50 MB por WiFi (D-017) no debe cortarse a los 30 s por defecto.
# --no-control-socket: no se usa, y Gunicorn intentaba crearlo en /home/app (solo lectura).
CMD ["gunicorn", "core.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", \
     "--timeout", "120", "--worker-tmp-dir", "/dev/shm", "--access-logfile", "-", \
     "--no-control-socket"]
