# Iteración 14 — Etiquetas navegables

| | |
|---|---|
| **Estado** | En curso desde el 2026-12-06 |
| **Decisiones** | D-072 |

## Objetivo

Que las etiquetas sirvan para navegar, como las categorías: su propia página con todo lo que las lleva, editables en Config y desde cada elemento, con un selector buscable en los formularios. Antes, ajustes de uso pedidos por el usuario.

## Pedido

| N° | Pedido | Estado |
|---|---|---|
| P1 | Botones de guardar alineados a la derecha | Hecho (paso 1) |
| P2 | El paginador también arriba de las listas, a la derecha | Hecho (paso 1) |
| P3 | Un problema al subir una imagen y luego otra (componente 68) | Revisado (paso 1) |
| P4 | Etiquetas navegables, comunes, editables en cada elemento y en Config, con selector buscable (de la iteración 12) | Pendiente: falta decidir si se comparten entre componentes y proyectos |

## Plan por pasos

| Paso | Qué | Estado |
|---|---|---|
| 1 | Ajustes de uso: guardar y paginador a la derecha, paginador arriba; soltar algo que no es un archivo avisa | Hecho |
| 2… | Etiquetas (se detalla al decidir P4) | Pendiente |

## Resultado de cada paso

### Paso 1 — Ajustes de uso (D-072)

- **Botones de guardar** (`parciales/botones_guardar.html`): a la derecha, arriba y abajo; la explicación de «seguir editando», también.
- **Paginador** (`parciales/paginacion.html`): arriba y abajo de cada lista (inventario, ubicaciones, proyectos, pedidos, bitácora, la bitácora de un proyecto e historial de agentes), a la derecha; el de arriba se llama «Páginas de resultados, arriba» para el lector de pantalla. `core.listas.paginar` guarda el rango como lista: el generador se gastaba en el paginador de arriba y el de abajo salía sin números (lo mostró la captura).
- **Subir una imagen y luego otra (P3):** en el servidor no hubo error: la primera se guardó (adjunto 78, 22:53) y el segundo intento nunca se envió (no llegó ningún POST). Causa probable, corregida: soltar algo que no es un archivo del equipo (una imagen arrastrada desde otra página) no hacía nada, sin aviso, o el navegador abría la imagen. Ahora `soltar_archivo.js` lo recibe y avisa «Lo que soltó no es un archivo del equipo…: guárdelo primero y suéltelo, o elíjalo con el botón». La revisión en navegador prueba eso y **subir dos imágenes seguidas al mismo componente** (quedan las dos).
- La prueba de subir sin JavaScript se desplaza hasta la miniatura antes de revisarla (es de carga diferida y, con más fotos, quedaba fuera de la vista).
- **Tests:** 902 pasan; revisión en navegador sin problemas.
