# Bibliotecas de front-end

Se sirven desde aquí, sin CDN (metodología §2.4). Se descargan del registro de npm con `test_files/descargar_vendor.py`, que compara cada paquete con su `dist.integrity` (SHA-512) antes de extraer solo los archivos listados.

Descargadas el 2026-12-05; SortableJS, el 2026-12-06 (D-055); las fuentes Atkinson Hyperlegible, el 2026-12-25 (D-084).

## Paquetes

| Paquete | Versión | Licencia | Archivos | Integridad del paquete (npm) |
|---|---|---|---|---|
| `bootstrap` | 5.3.9 | MIT | `bootstrap/css/bootstrap.min.css`, `bootstrap/css/bootstrap.min.css.map`, `bootstrap/js/bootstrap.bundle.min.js`, `bootstrap/js/bootstrap.bundle.min.js.map` | `sha512-20cU0rcfw8WdxtVbmfU+xT2EjvVTw9Ror/h1Qvd7DXCujRg8OO9mdBCsmTHdJFf3BuadmBNJtgIuUXsBqSkk/w==` |
| `bootstrap-icons` | 1.13.2 | MIT | `bootstrap-icons/bootstrap-icons.min.css`, `bootstrap-icons/fonts/bootstrap-icons.woff2`, `bootstrap-icons/fonts/bootstrap-icons.woff` | `sha512-fAU1Ly3dH7hwRg+CB8EZ0Vl0fF80zgXHeUVJyfUOKzoURr+TbwISbCW5tKUoQLERaWYG2emTCybcPbD96hdD1A==` |
| `htmx.org` | 2.0.11 | 0BSD | `htmx/htmx.min.js` | `sha512-Thx/WtpeOQqSrqBCw/A1cwGJGg4UrVa3+sW0GmrM3p4gJgO89ecH4qtbnyzDDWFvBTqjnIMCgELTNt636dtamA==` |
| `mermaid` | 12.4.1 | MIT | `mermaid/mermaid.min.js` | `sha512-8uCLCSeow+N6CrNzAB54lbNFipC1DOPXZeOTeSlfvJaNUohg0A9eebmJNxs4Ik/OyEDqmF2thvyCzkwkmNnTtg==` |
| `sortablejs` | 1.15.7 | MIT | `sortable/Sortable.min.js` | `sha512-Kk8wLQPlS+yi1ZEf48a4+fzHa4yxjC30M/Sr2AnQu+f/MPwvvX9XjZ6OWejiz8crBsLwSq8GHqaxaET7u6ux0A==` |
| `@fontsource-variable/atkinson-hyperlegible-next` | 6.0.0 | OFL-1.1 | `atkinson/atkinson-hyperlegible-next-latin-wght-normal.woff2`, `atkinson/atkinson-hyperlegible-next-latin-ext-wght-normal.woff2` | `sha512-M9xWukv2Kd9AdsxTAsU7DlKJxhOz2qFlGgrinkBxEWAD/IO0YUWUo3rHmQfWO+YWwPiNgd3YN9NsVs6/+NvN4w==` |
| `@fontsource-variable/atkinson-hyperlegible-mono` | 6.0.0 | OFL-1.1 | `atkinson/atkinson-hyperlegible-mono-latin-wght-normal.woff2` | `sha512-APQCMD2UqhVzEke3OT5FBdYo6h3C9mfXcpWxZlZ0dwOe3fIOPl2Y77xS02H9oMhhkV7PHRhaEMSRj3icUCbWiQ==` |

Cada carpeta incluye el `LICENSE` de cada paquete.

## Huellas de los archivos (SHA-256)

Un test compara estas huellas con los archivos: si alguien modifica un archivo de `static/vendor/`, falla.

| Archivo | SHA-256 |
|---|---|
| `atkinson/LICENSE-mono` | `1ebb31cf7393164f20d10c1d48406cddb5314feff8465531cf1e4ba37e9dd740` |
| `atkinson/LICENSE-next` | `aca6a428580965d2297d1b718042dd427c2a9443ece3b0d02d758e161e0c4030` |
| `atkinson/atkinson-hyperlegible-mono-latin-wght-normal.woff2` | `98129880b10eb55dd36fc7520ecfe42e19c7926a2eade465c2c96b2dd4d062fe` |
| `atkinson/atkinson-hyperlegible-next-latin-ext-wght-normal.woff2` | `1737c04f5f04aed14bca3a97e5833cc6202b248c612e72880fc2388a47cc2827` |
| `atkinson/atkinson-hyperlegible-next-latin-wght-normal.woff2` | `0a86f2809c02d36f64c82fb06bab8feb83f7148d6debfcc1d173617d8f537c5d` |
| `bootstrap-icons/LICENSE` | `0fb3e11bd57e896c5a512afd64864d28a37de45d19835016c87ca1ad19ead969` |
| `bootstrap-icons/bootstrap-icons.min.css` | `79c99c1a1e0e937f808a58165728b7ed00800f02ef5efcfcd10dfe71464e675d` |
| `bootstrap-icons/fonts/bootstrap-icons.woff` | `24929e8a44da027588f833d4e82240ee734bd65bf962b08b0545af58a9ce80fa` |
| `bootstrap-icons/fonts/bootstrap-icons.woff2` | `2b7689746f87e0beeae25338bc021dd2515c2f6f003f3d3d064d878d380b2150` |
| `bootstrap/LICENSE` | `bc0cd18d94c028f1c0b62ec9fdaddcb9921c1e07c29cf52dc7df8cca9daf2488` |
| `bootstrap/css/bootstrap.min.css` | `9caac977a0af0c2229abd397eee3345899c4020da2a1a0b711c1cc543fe3719d` |
| `bootstrap/css/bootstrap.min.css.map` | `18f584922933e424f32ec9484c9b4acdfda2706d303c6ed1bdf2db1bf0ab7ad3` |
| `bootstrap/js/bootstrap.bundle.min.js` | `4ad2ad30a7df1fa0a615c4cfeb1aeffbe92019a8dff0262c99464acbd56dca5c` |
| `bootstrap/js/bootstrap.bundle.min.js.map` | `b42b15c99f0aa4a8ab19ff5c865114bc3be412f00e458314e742554f7a835b5f` |
| `htmx/LICENSE` | `d3d2456f76414f2456104660ebd65aff1c04cd7966b942bdabd63f3cdb316a38` |
| `htmx/htmx.min.js` | `d6fdc75f204e6bdefa99b69bf1e6d4ac69b8a364f77929f45c13476b4000f717` |
| `mermaid/LICENSE` | `ec9fb67dcb25eccc416ed56e1aab819222c805a2a4bfe4cb19e7556bf2ffde80` |
| `mermaid/mermaid.min.js` | `9b5293fd4b93ee841010d1089147c585d2a29a7f9605070d2a0d8d3c32f90820` |
| `sortable/LICENSE` | `e94dfc31e800d169257569db270457c9f028440c9ccae41e7eb78b2db18f1298` |
| `sortable/Sortable.min.js` | `bf4241bc73fef7f11c59a283a69fe8051cdd31c6d8ff5a2b9ba219e7831fcf76` |

## Cómo actualizar

1. Revisar las notas de la versión nueva, sobre todo los cambios de seguridad y los que rompen compatibilidad.
2. Cambiar la versión en `PAQUETES` de `test_files/descargar_vendor.py`.
3. Ejecutar `venv/bin/python -I test_files/descargar_vendor.py` desde la raíz del proyecto.
4. Reemplazar la tabla de paquetes con la que imprime el script y regenerar la de huellas:
   `cd static/vendor && find . -type f ! -name VERSIONES.md | sort | xargs sha256sum`.
5. Correr los tests y la revisión en navegador, y anotar la actualización en la iteración en curso.
