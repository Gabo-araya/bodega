# Operación

Cómo mantener Bodega funcionando en el M720q: arranque, actualización, respaldos, restauración y problemas comunes. Corre en la red de la casa, sin HTTPS (D-012), así que reemplaza al `PRODUCCION.md` de la metodología.

Todos los comandos se ejecutan desde la carpeta del proyecto.

## Arranque y estado

- **Arranca solo con el equipo:** el servicio `docker` está habilitado y los contenedores tienen `restart: unless-stopped` (`APP_RESTART` en `.env`). Si se detienen a mano con `docker compose stop`, no vuelven hasta `docker compose up -d`.
- **Dirección:** `http://192.168.1.4:8001/` desde la red de la casa; `http://127.0.0.1:8001/` desde el M720q.

| Tarea | Comando |
|---|---|
| Estado (ambos deben decir `healthy`) | `docker compose ps` |
| Salud de la aplicación | `curl http://127.0.0.1:8001/salud/` → `{"estado": "ok"}` |
| Logs | `docker compose logs -f web` (o `db`) |
| Detener | `docker compose stop` |
| Levantar | `docker compose up -d` |

## Actualizar

Después de cambiar el código (un commit nuevo) o cada mes, para recibir los parches de seguridad de las imágenes base:

```bash
# 1. Respaldo previo (ver más abajo)
# 2. Reconstruir con las imágenes base al día
docker compose build --pull
# 3. Migrar ANTES de reemplazar el contenedor que está corriendo
docker compose run --rm web python manage.py migrate
# 4. Reemplazar los contenedores y comprobar
docker compose up -d
docker compose ps
curl http://127.0.0.1:8001/salud/
```

## Respaldos

Hay que respaldar **dos cosas**: la base de datos y la carpeta `data/media` (fotos, manuales y diagramas, desde la iteración 2). Una sin la otra pierde sentido.

- **Destino: otro disco** (externo o NAS). Un respaldo en el mismo disco no sirve si el disco falla.
- **Nunca copiar `data/postgres` con la base en uso:** la copia puede quedar corrupta. Se usa `pg_dump`.
- **"Descargar la base (SQLite)"** (página de inicio, D-027) **no es un respaldo**: no trae usuarios, auditoría ni los archivos adjuntos, y Bodega no la puede restaurar. Sirve para consultar los datos con otras herramientas.
- **Frecuencia sugerida:** al menos una vez por semana, y siempre antes de actualizar.
- **Cifrado:** si el disco de respaldo sale de la casa, debe estar cifrado (LUKS) o los archivos cifrados con `gpg`.
- **El `.env` no va con los respaldos:** guardar su contenido en un gestor de contraseñas. Sin él se puede restaurar igual, creando un `.env` nuevo.

```bash
DESTINO=/ruta/al/otro/disco/bodega      # Cambiar por la ruta real
FECHA=$(date +%F)
mkdir -p "$DESTINO"

# Base de datos, en formato comprimido de PostgreSQL
docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -Fc "$POSTGRES_DB"' > "$DESTINO/bodega-$FECHA.dump"

# Archivos subidos
tar -C data -czf "$DESTINO/media-$FECHA.tar.gz" media

ls -lh "$DESTINO"
```

**Retención sugerida:** 7 diarios, 4 semanales y 12 mensuales. Borrar a mano los más antiguos.

## Restauración de prueba (una vez al mes)

Un respaldo que nunca se restauró no es un respaldo. Esto lo restaura en una base aparte, sin tocar la real:

```bash
RESPALDO="$DESTINO/bodega-AAAA-MM-DD.dump"     # El respaldo a probar

docker compose exec -T db sh -c 'dropdb -U "$POSTGRES_USER" --if-exists bodega_restauracion && createdb -U "$POSTGRES_USER" bodega_restauracion && pg_restore -U "$POSTGRES_USER" -d bodega_restauracion --no-owner' < "$RESPALDO"

# ¿Están los datos? (por ejemplo, la cantidad de usuarios)
docker compose exec -T db sh -c 'psql -U "$POSTGRES_USER" -d bodega_restauracion -tAc "select count(*) from auth_user"'

# Limpiar
docker compose exec -T db sh -c 'dropdb -U "$POSTGRES_USER" bodega_restauracion'

# Archivos: listar el contenido sin extraerlo
tar -tzf "$DESTINO/media-AAAA-MM-DD.tar.gz" | head
```

## Restauración real (si se perdieron los datos)

```bash
docker compose stop web
docker compose exec -T db sh -c 'dropdb -U "$POSTGRES_USER" --if-exists "$POSTGRES_DB" && createdb -U "$POSTGRES_USER" "$POSTGRES_DB" && pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --no-owner' < "$RESPALDO"
tar -C data -xzf "$DESTINO/media-AAAA-MM-DD.tar.gz"
docker compose up -d
```

Si se perdió el equipo completo: instalar según [DESARROLLO.md](DESARROLLO.md) hasta `docker compose up -d --build` (sin crear usuarios, porque vienen en el respaldo), y luego restaurar como arriba.

## Usuarios y contraseñas

Hay dos cuentas, `admin` y `gabo`, ambas superusuarios (D-013). `gabo` es el respaldo de `admin`. Si se olvidan las dos, desde el M720q siempre se puede cambiar la contraseña con `changepassword` (abajo): no hace falta saber la anterior.

| Tarea | Comando |
|---|---|
| Cambiar una contraseña | `docker compose exec web python manage.py changepassword gabo` |
| Desbloquear una cuenta tras 5 intentos fallidos | `docker compose exec web python manage.py axes_reset_username gabo` |
| Ver los intentos registrados | `docker compose exec web python manage.py axes_list_attempts` |
| Crear otra cuenta | `docker compose exec web python manage.py createsuperuser` |

Sin hacer nada, un bloqueo se levanta solo después de una hora.

## Problemas comunes

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| Desde la notebook dice **"Bad Request (400)"** | Se entró con una IP o nombre que no está en `DJANGO_ALLOWED_HOSTS` | Agregarlo en `.env` y `docker compose up -d` |
| Desde la notebook **no carga** | El M720q cambió de IP, o la notebook no está en la misma red | `ip -4 -br addr` en el M720q. Conviene **reservar la IP en el router** (DHCP estático) |
| `docker compose up` falla con "port is already allocated" | Otro programa usa el puerto 8001 o 5433 | Cambiar `APP_PUERTO_WEB` o `APP_PUERTO_DB` en `.env` (y el puerto de `DATABASE_URL`) |
| `web` queda `unhealthy` | La base no responde o la aplicación no arranca | `docker compose logs web` y `docker compose logs db` |
| "DJANGO_SECRET_KEY es de ejemplo o demasiado corta" | Falta completar `.env` | Generar una clave (ver [DESARROLLO.md](DESARROLLO.md)) |
| "El formulario venció" | La página quedó abierta mucho tiempo | Recargar y volver a enviar |
| Una subida dice "El archivo pesa más de 50 MB" | El límite de D-017 | Reducir el archivo (un PDF escaneado se puede comprimir) o dividirlo. Para subir el límite: `ADJUNTOS_TAMANO_MAXIMO` en `settings.py` y, si las subidas tardan más de 2 minutos, `--timeout` en el `Dockerfile` |
| `web` se reinicia en bucle con `Permission denied: '/app/staticfiles/'` | Se puso `FILE_UPLOAD_PERMISSIONS` en `settings.py`: también alcanza a `collectstatic`, que corre como root al construir la imagen | Los permisos de los adjuntos van solo en `STORAGES['default']['OPTIONS']` |

## Mantenimiento

| Cada | Tarea |
|---|---|
| Semana | Respaldo |
| Mes | `docker compose build --pull` y actualizar (ver arriba); restauración de prueba |
| Cuando aparezca | Versión nueva de Django 5.2.x (parches de seguridad): actualizar `requirements.txt` |
