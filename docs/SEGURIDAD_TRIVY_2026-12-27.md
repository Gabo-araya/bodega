# Análisis de seguridad con Trivy — Bodega

**Fecha:** 2026-12-27 · **Trivy:** 0.77.0 (base de vulnerabilidades descargada el mismo día) · **Commit:** `970f03c`

> **Actualización del mismo día:** se quitó `pip` de la imagen web, se reconstruyó y se volvió a escanear. En Python quedó solo el CVE de pillow (de 7 a 1); los CVE de Debian no cambiaron. Contenedor sano y 1003 tests correctos. Las tablas muestran el estado **anterior** al cambio.

## Resumen

- **No encontré nada que exija actuar de urgencia.** Trivy no detectó secretos en el árbol del proyecto ni en la imagen web, y el `Dockerfile` pasa sus 27 comprobaciones.
- **En las dependencias de Python de la aplicación hay un solo CVE** (pillow, medio, sin versión corregida).
- Lo único corregible desde este repo era `pip` en la imagen web (6 CVE). **Ya está corregido.**
- Las imágenes arrastran muchos CVE de Debian, **ninguno con parche disponible** hoy.
- Las cifras grandes de `gosu` (imagen de PostgreSQL) casi seguro no aplican.

## Alcance

| Objetivo | Qué se revisó |
|---|---|
| Árbol del proyecto (sin `venv/` ni `.git/`) | Vulnerabilidades, secretos, configuración |
| Imagen `bodega-web:local` | Paquetes del sistema y de Python, secretos, configuración |
| Imagen `postgres:17-trixie` | Paquetes del sistema y binarios, secretos, configuración |
| `pip freeze` de `venv/` y de `mcp_bodega/.venv` | Vulnerabilidades (incluye desarrollo y dependencias transitivas) |
| Versiones de `static/vendor/VERSIONES.md` | Vulnerabilidades, mediante un lockfile temporal |

## Resultados

### Dependencias y código del proyecto

| Objetivo | Resultado |
|---|---|
| `requirements.txt` y `venv/` completo | 1 media |
| `mcp_bodega` (entorno completo) | 0 |
| Bootstrap 5.3.9, Bootstrap Icons 1.13.2, htmx 2.0.11, Mermaid 12.4.1, SortableJS 1.15.7 | 0 |
| `Dockerfile` | 27 correctas, 0 fallas |
| Secretos | 0 |

**CVE-2026-137940 · pillow 13.0.0 · media.** Denegación de servicio por desborde de enteros en `ImageMath`. Sin versión corregida. No encontré usos de `ImageMath` en el código de Bodega; solo `Image.open`, con los formatos restringidos (`archivos/revision.py:136`). **Acción:** ninguna por ahora; revisar cuando salga una versión nueva.

Las bibliotecas JavaScript se revisaron solo por su versión directa. Las dependencias empaquetadas dentro de `mermaid.min.js` no quedan cubiertas.

### Imágenes Docker

CVE únicos por severidad (un mismo CVE puede afectar varios paquetes):

| Componente | Críticas | Altas | Medias | Bajas | Sin clasificar | Con parche |
|---|---:|---:|---:|---:|---:|---:|
| Web · Debian 13.8 | 0 | 16 | 52 | 35 | 29 | 0 |
| Web · Python | 0 | 0 | 6 | 1 | 0 | 6 |
| PostgreSQL · Debian 13.8 | 1 | 26 | 75 | 65 | 30 | 0 |
| PostgreSQL · `gosu` | 1 | 29 | 32 | 4 | 0 | 66 |

#### Web: `pip` 25.0.1 (corregido)

CVE-2025-8869, CVE-2026-1703, CVE-2026-3219, CVE-2026-6357, CVE-2026-8643 y CVE-2026-13346. Se explotan al **instalar** paquetes maliciosos. La aplicación no instala nada en ejecución y el contenedor es de solo lectura, así que el riesgo real es bajo. El séptimo hallazgo de Python es el de pillow.

#### Debian, ambas imágenes (sin parche)

Las altas se concentran en `util-linux`, `sqlite`, `glibc`, `ncurses`, `systemd`, `acl`, `dpkg` y `perl`; en PostgreSQL se suman `libxml2`, `krb5` y `gnupg`. La crítica es CVE-2026-6653 (`libxml2`, denegación de servicio con XML manipulado).

Valoración propia, no verificada CVE por CVE:

- **`util-linux`, `systemd`, `acl`:** escaladas locales. Los procesos corren sin root, sin capacidades efectivas y con `no-new-privileges`.
- **`sqlite`:** la aplicación usa PostgreSQL. SQLite solo aparece al exportar (`core/exportar_sqlite.py`), sobre un archivo que genera la propia aplicación.
- **`libxml2`:** requiere hacer llegar XML a las funciones XML de PostgreSQL. La base solo escucha en `127.0.0.1` y en la red interna de Docker.
- **`glibc` (CVE-2026-146838, conversión de caracteres):** es la que menos puedo descartar, porque glibc la usa todo el sistema. Conviene seguirla.

#### PostgreSQL: `gosu` compilado con Go 1.24.6

Incluye la crítica CVE-2025-68121 (validación de certificados TLS). Trivy marca la librería estándar de Go completa, pero `gosu` solo cambia de usuario al arrancar y no abre conexiones de red. Lo considero **no explotable**. Solo lo puede corregir la imagen oficial.

#### PostgreSQL: otros avisos

| Aviso | Valoración |
|---|---|
| DS-0002 (alta): la imagen no declara un usuario sin root | Mitigado en ejecución: el proceso principal corre como UID 999, sin capacidades efectivas y con `NoNewPrivs=1` |
| DS-0026 (baja): sin `HEALTHCHECK` | Cubierto: `compose.yaml` define uno |
| Clave privada en `/etc/ssl/private/ssl-cert-snakeoil.key` (alta) | Certificado de prueba que viene en la imagen pública. No se usa: `ssl = off` |

## Recomendaciones

1. ~~**Quitar `pip` de la imagen web.**~~ Hecho; elimina los 6 CVE. En `Dockerfile`:

   ```dockerfile
   RUN pip install -r requirements.txt && pip uninstall -y pip
   ```

2. **Reconstruir cada cierto tiempo** para recibir los parches de Debian cuando salgan:

   ```bash
   docker compose build --pull web && docker compose pull db && docker compose up -d
   ```

3. **Repetir el escaneo** después de reconstruir:

   ```bash
   trivy fs --scanners vuln,secret,misconfig --skip-dirs venv .
   trivy image --ignore-unfixed bodega-web:local
   trivy image --ignore-unfixed postgres:17-trixie
   ```

   `--ignore-unfixed` deja solo lo que se puede corregir.

## Lo que este análisis no cubre

- **La lógica de la aplicación.** Trivy no analiza el código Django: permisos, inyecciones, XSS, subida de archivos o API de agentes quedan fuera. Un «0» aquí no dice nada sobre eso. La carpeta `CLAUDE-SECURITY-20261227-025809/` tiene un escaneo preparado, sin informe de resultados.
- **`compose.yaml`.** Trivy no evalúa archivos de Compose.
- **El historial de git.** Los secretos se buscaron solo en los archivos actuales.
- **Contraseñas genéricas.** La detección de secretos se basa en patrones conocidos; que no marque `.env` no significa que no tenga secretos. Ese archivo está ignorado por git y por Docker, con permisos `600`.
