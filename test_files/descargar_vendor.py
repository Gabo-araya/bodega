"""Descarga bibliotecas de JavaScript y CSS del registro de npm, verificadas por SHA-512.

- static/vendor/: el front-end que sirve la aplicación.
- test_files/vendor/: lo que solo usan las pruebas (axe-core), que nunca se sirve.

Uso (desde la raíz del proyecto):
    venv/bin/python -I test_files/descargar_vendor.py

Para actualizar una biblioteca: cambiar su versión en PAQUETES, ejecutar el script, revisar
el cambio en el navegador y copiar la tabla que imprime en el VERSIONES.md de su carpeta.

Metodología §2.4: sin CDN; cada paquete se compara con `dist.integrity` del registro antes de
extraer nada, y solo se extraen los archivos listados (nunca el paquete completo).
"""

import base64
import hashlib
import io
import json
import sys
import tarfile
import urllib.request
from pathlib import Path

REGISTRO = 'https://registry.npmjs.org'
RAIZ = Path(__file__).resolve().parent.parent
FRONT_END = RAIZ / 'static' / 'vendor'
PRUEBAS = RAIZ / 'test_files' / 'vendor'
LIMITE_BYTES = 40 * 1024 * 1024  # El más grande, mermaid, pesa 28 MB comprimido

# paquete: (versión, licencia, carpeta, {ruta dentro de package/: ruta dentro de la carpeta})
PAQUETES = {
    'bootstrap': (
        '5.3.9',
        'MIT',
        FRONT_END,
        {
            'dist/css/bootstrap.min.css': 'bootstrap/css/bootstrap.min.css',
            # El .map va porque el CSS y el JS lo citan y el almacenamiento con manifiesto
            # de Django falla si una referencia no existe.
            'dist/css/bootstrap.min.css.map': 'bootstrap/css/bootstrap.min.css.map',
            'dist/js/bootstrap.bundle.min.js': 'bootstrap/js/bootstrap.bundle.min.js',
            'dist/js/bootstrap.bundle.min.js.map': 'bootstrap/js/bootstrap.bundle.min.js.map',
            'LICENSE': 'bootstrap/LICENSE',
        },
    ),
    'bootstrap-icons': (
        '1.13.2',
        'MIT',
        FRONT_END,
        {
            'font/bootstrap-icons.min.css': 'bootstrap-icons/bootstrap-icons.min.css',
            'font/fonts/bootstrap-icons.woff2': 'bootstrap-icons/fonts/bootstrap-icons.woff2',
            'font/fonts/bootstrap-icons.woff': 'bootstrap-icons/fonts/bootstrap-icons.woff',
            'LICENSE': 'bootstrap-icons/LICENSE',
        },
    ),
    'htmx.org': (
        '2.0.11',
        '0BSD',
        FRONT_END,
        {
            'dist/htmx.min.js': 'htmx/htmx.min.js',
            'LICENSE': 'htmx/LICENSE',
        },
    ),
    # DOC-4, D-041: solo el archivo minificado autónomo; se carga en un marco aparte.
    'mermaid': (
        '12.4.1',
        'MIT',
        FRONT_END,
        {
            'dist/mermaid.min.js': 'mermaid/mermaid.min.js',
            'LICENSE': 'mermaid/LICENSE',
        },
    ),
    # D-055: ordenar arrastrando, con el dedo también; solo el archivo minificado.
    'sortablejs': (
        '1.15.7',
        'MIT',
        FRONT_END,
        {
            'Sortable.min.js': 'sortable/Sortable.min.js',
            'LICENSE': 'sortable/LICENSE',
        },
    ),
    # D-084: las fuentes del estilo Material (variables, subconjuntos latinos).
    '@fontsource-variable/atkinson-hyperlegible-next': (
        '6.0.0',
        'OFL-1.1',
        FRONT_END,
        {
            'files/atkinson-hyperlegible-next-latin-wght-normal.woff2': (
                'atkinson/atkinson-hyperlegible-next-latin-wght-normal.woff2'
            ),
            'files/atkinson-hyperlegible-next-latin-ext-wght-normal.woff2': (
                'atkinson/atkinson-hyperlegible-next-latin-ext-wght-normal.woff2'
            ),
            'LICENSE': 'atkinson/LICENSE-next',
        },
    ),
    '@fontsource-variable/atkinson-hyperlegible-mono': (
        '6.0.0',
        'OFL-1.1',
        FRONT_END,
        {
            'files/atkinson-hyperlegible-mono-latin-wght-normal.woff2': (
                'atkinson/atkinson-hyperlegible-mono-latin-wght-normal.woff2'
            ),
            'LICENSE': 'atkinson/LICENSE-mono',
        },
    ),
    'axe-core': (
        '4.14.1',
        'MPL-2.0',
        PRUEBAS,
        {
            'axe.min.js': 'axe-core/axe.min.js',
            'LICENSE': 'axe-core/LICENSE',
        },
    ),
}


def leer(url):
    # Solo URL fijas del registro de npm, por HTTPS.
    if not url.startswith(REGISTRO + '/'):
        raise ValueError(f'URL fuera del registro: {url}')
    with urllib.request.urlopen(url, timeout=30) as respuesta:  # noqa: S310
        datos = respuesta.read(LIMITE_BYTES + 1)
    if len(datos) > LIMITE_BYTES:
        raise ValueError(f'{url} supera el límite de tamaño')
    return datos


def descargar(paquete, version, carpeta, archivos):
    meta = json.loads(leer(f'{REGISTRO}/{paquete}/{version}'))
    integridad = meta['dist']['integrity']
    algoritmo, esperado = integridad.split('-', 1)
    if algoritmo != 'sha512':
        raise ValueError(f'{paquete}: integridad {algoritmo}, se exige sha512')

    tarball = leer(meta['dist']['tarball'])
    obtenido = base64.b64encode(hashlib.sha512(tarball).digest()).decode()
    if obtenido != esperado:
        raise ValueError(f'{paquete} {version}: el SHA-512 no coincide con el registro')

    with tarfile.open(fileobj=io.BytesIO(tarball), mode='r:gz') as tar:
        for origen, destino in archivos.items():
            miembro = tar.getmember(f'package/{origen}')
            if not miembro.isfile():
                raise ValueError(f'{paquete}: {origen} no es un archivo normal')
            ruta = (carpeta / destino).resolve()
            if not ruta.is_relative_to(carpeta):
                raise ValueError(f'Ruta de destino fuera de {carpeta}: {destino}')
            ruta.parent.mkdir(parents=True, exist_ok=True)
            ruta.write_bytes(tar.extractfile(miembro).read())
    return integridad


def main():
    filas = {}
    for paquete, (version, licencia, carpeta, archivos) in PAQUETES.items():
        integridad = descargar(paquete, version, carpeta, archivos)
        lista = ', '.join(f'`{d}`' for d in archivos.values() if not d.endswith('LICENSE'))
        fila = f'| `{paquete}` | {version} | {licencia} | {lista} | `{integridad}` |'
        filas.setdefault(carpeta, []).append(fila)
        print(f'OK {paquete} {version}', file=sys.stderr)
    for carpeta, filas_carpeta in filas.items():
        print(f'\n{carpeta.relative_to(RAIZ)}/VERSIONES.md\n')
        print('| Paquete | Versión | Licencia | Archivos | Integridad del paquete (npm) |')
        print('|---|---|---|---|---|')
        print('\n'.join(filas_carpeta))


if __name__ == '__main__':
    main()
