# Bodega

Inventario personal de componentes de electrónica y microcontroladores, y bitácora de proyectos DIY.

Responde cuatro preguntas: **¿qué tengo y dónde está?**, **¿qué me falta comprar?**, **¿qué puedo hacer con lo que tengo?** y **¿qué aprendí?** Con lo aprendido se arman después artículos para un blog personal.

Corre en un equipo de la casa (el M720q) y se usa desde la red de la casa en **`http://192.168.1.4:8001/`**.

> **Estado:** iteración 18 cerrada; el PRD está completo. Funcionan el inventario (con fotos y documentos), los pedidos (recibirlos suma al inventario), los proyectos (objetivos, tareas y materiales que reservan o se descuentan del inventario), la lista de compras calculada, la bitácora de cada proyecto (con entrada rápida desde el celular y una página con todas las entradas) y la exportación de un proyecto como borrador de artículo para el blog (Markdown y HTML con sus fotos). Todo se encuentra desde una búsqueda global sin tildes, y el inicio muestra lo que pasa en el taller y lo que se puede armar hoy. El inventario se descarga en CSV y la base completa en SQLite. Los ajustes a mano llevan su motivo, los componentes tienen etiquetas, cada proyecto muestra su costo estimado y cuánto le falta para armarse, la bitácora cita componentes, objetivos y tareas, y el Markdown dibuja diagramas Mermaid. Tiene temas claro y oscuro en estilo Material con superficies en relieve, y el menú se pliega en el celular. Cada proyecto tiene una galería con las fotos de su bitácora, se duplica como punto de partida de otro y se relaciona con otros; los componentes tienen equivalentes que cuentan al ver qué se puede armar, y cada compra muestra su costo unitario todo incluido. Un datasheet sirve a varios componentes, cada proyecto anota dónde se publicó su artículo, los archivos se arrastran a la página, las listas largas se buscan al escribir y un componente se clona. El menú es corto, con la búsqueda siempre a la vista; categorías, ubicaciones y tiendas se editan en Config y se ordenan arrastrando; una categoría o una ubicación nueva se crea sin salir del formulario, y cada componente se reconoce por su foto en el inventario. Las ubicaciones tienen fotos y su pestaña en el inventario, una estrella marca la foto principal de cada cosa, las imágenes se abren en un visor, los `.md` se leen formateados y hay ayuda por temas y un mapa del sitio, que el buscador también encuentra. Un agente de IA como Claude Code consulta Bodega, y con permiso anota sin poder borrar, por una API con tokens revocables y un historial de todo lo que hace (`mcp_bodega/`). Las etiquetas tienen su página, se ponen con un selector que crea al vuelo y se renombran o fusionan en Config; el buscador llega a todo y separa los resultados por tipo. Los textos en Markdown se escriben con una barra de formato y vista previa, y la ayuda admite notas y temas propios. El inicio muestra el taller en números y los proyectos, y desde cualquier página se anota en la bitácora; las cantidades se ajustan desde la lista del inventario y las ubicaciones se manejan en un solo lugar. Ver el [historial](docs/HISTORIAL.md) y el [estado de los requisitos](docs/PRD-bodega.md#13-estado-de-los-requisitos).

## Stack

Docker + Django 5.2 (LTS) + PostgreSQL 17 + HTMX 2 + Bootstrap 5, según la [metodología](docs/metodologia.md).

## Inicio rápido

Requisitos: Ubuntu con Python 3.12 y Docker con Compose v2.

```bash
cp .env.example .env && chmod 600 .env     # y completar los cambiar-...
mkdir -p data/postgres data/media
docker compose up -d --build
docker compose exec web python manage.py migrate
docker compose exec web python manage.py createsuperuser
```

El detalle está en [DESARROLLO.md](docs/DESARROLLO.md).

## Comandos útiles

| Tarea | Comando |
|---|---|
| Ver el estado | `docker compose ps` |
| Ver los logs | `docker compose logs -f web` |
| Tests | `venv/bin/pytest` |
| Estilo | `venv/bin/ruff check .` y `venv/bin/ruff format .` |
| Revisión en navegador | `venv/bin/python test_files/revision_navegador.py` |
| Respaldo | ver [OPERACION.md](docs/OPERACION.md#respaldos) |

## Documentos

| Documento | Contenido |
|---|---|
| [PRD-bodega.md](docs/PRD-bodega.md) | El producto: visión, requisitos y su prioridad |
| [ARQUITECTURA.md](docs/ARQUITECTURA.md) | Cómo está construido hoy |
| [DECISIONES.md](docs/DECISIONES.md) | Las decisiones vigentes y los riesgos aceptados |
| [DESARROLLO.md](docs/DESARROLLO.md) | Instalación, trabajo diario, tests y cómo agregar una pantalla |
| [OPERACION.md](docs/OPERACION.md) | Arranque, actualización, respaldos, restauración y problemas comunes |
| [HISTORIAL.md](docs/HISTORIAL.md) | Las iteraciones, cada una con su documento |
| [metodologia.md](docs/metodologia.md) | Cómo se trabaja en el proyecto |
| [static/vendor/VERSIONES.md](static/vendor/VERSIONES.md) | Bibliotecas de front-end y sus huellas |
