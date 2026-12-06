# Iteración 13 — Conectar un agente de IA (MCP)

| | |
|---|---|
| **Estado** | En curso desde el 2026-12-06 |
| **Decisiones** | D-069 |

## Objetivo

Que un agente de IA como Claude Code consulte Bodega (y, en un segundo momento, cree y edite sin eliminar), con **un historial de todo lo que hace** y un acceso que el usuario controla y revoca.

## Pedido y evaluación

| N° | Pedido | Qué había | Dificultad |
|---|---|---|---|
| P1 | Un servidor MCP pequeño, con token de solo lectura, y que queden registradas todas las acciones del agente en un historial | Nada: Bodega solo tenía páginas para personas, con sesión | Media: una API JSON con tokens, el historial y el servidor MCP |
| P2 | Después, crear y editar sin eliminar (elegido: «Lectura primero, escritura después») | — | Media |

## Decisiones del usuario

1. **Orden:** cerrar la 12 y hacer el MCP en la 13; las etiquetas, en la 14.
2. **Acceso:** «Lectura primero, escritura después (Recomendado)», siempre con historial y sin eliminar.
3. **Dónde corre Claude Code:** en el M720q por ahora (el mismo equipo de Bodega); quizás también en el notebook, por el WiFi de la casa.

## Diseño

- **App `agentes`** (D-069):
  - `TokenAgente`: nombre, permiso (solo lectura, o lectura y escritura), un prefijo visible para reconocerlo y la **huella SHA-256** del token; nunca el token. Se muestra una sola vez al crearlo. Se **revoca**, no se borra: su historial queda.
  - `AccionAgente`: cada llamada del agente, con cuándo, qué token, qué herramienta, sus parámetros, la respuesta (código y resumen), la IP y cuánto tardó. No se edita ni se borra desde Bodega.
  - En Config › **Agentes** (solo staff): crear y revocar tokens y ver el historial.
- **API** en el mismo Django y contenedor, bajo `/api/v1/`: JSON, autenticada con `Authorization: Bearer <token>` (sin sesión ni cookies, así que sin CSRF), un límite de peticiones por minuto por token y cada llamada al historial, también las rechazadas.
- **Servidor MCP** en Python (`mcp_bodega/`), fuera del contenedor: Claude Code lo lanza al usarlo (`claude mcp add`). Solo conoce la dirección de Bodega y el token (en una variable de entorno, nunca en el repositorio); no tiene acceso a la base.
  - **En el M720q**, por `http://localhost:8001`: el token no sale del equipo.
  - **Desde el notebook**, por `http://<IP del M720q>:8001`, sin HTTPS (D-012): el token viaja por el WiFi de la casa. Para un token de solo lectura el riesgo es bajo; uno de escritura conviene usarlo solo en el M720q, o con HTTPS si D-012 cambia.

## Plan por pasos

| Paso | Contenido | Estado |
|---|---|---|
| 1 | Tokens e historial: modelos, Config › Agentes (crear, mostrar una vez, revocar) e historial | Hecho |
| 2 | API de lectura: buscar, componente, dónde está, qué hay en una ubicación, por comprar, pedidos en camino, proyecto y su bitácora, ayuda; cada llamada al historial, con límite por minuto | Pendiente |
| 3 | Servidor MCP de lectura, registro en Claude Code (M720q y notebook) y prueba real | Pendiente |
| 4 | Escritura sin eliminar: anotar por comprar, entrada de bitácora y ajustar una cantidad con motivo, con un token de escritura | Pendiente |
| 5 | El MCP de escritura, la ayuda y el mapa al día | Pendiente |
| 6 | Revisión en navegador, documentación y cierre | Pendiente |

## Resultado de cada paso

### Paso 1 — Tokens e historial

- **Archivos:** app nueva `agentes` (`models.py`: `TokenAgente`, `AccionAgente`, `huella`; `admin.py`, solo para mirar; `config.py`: `lista`, `revocar`, `historial`, `solo_staff`), migración `agentes/0001_tokens_e_historial`; rutas en `core/urls_config.py`; plantillas `agentes/lista.html`, `agentes/revocar.html`, `agentes/historial.html` y `agentes/parciales/historial_resultados.html`; tarjeta en `core/config.html`; `core/formularios.py` (los `RadioSelect` con `form-check-input`); `test_files/test_iteracion_13_tokens.py`.
- **Cómo es:** el token es `bdg_` y 43 caracteres al azar (`secrets.token_urlsafe(32)`); se guarda su huella SHA-256 (sin sal: es largo y al azar) y los primeros 12 caracteres para reconocerlo. La respuesta que lo muestra no redirige y va con `Cache-Control: no-store`. El historial es una lista HTMX con filtros por token y resultado.
- **Seguridad:** solo staff (403 para los demás, también al crear); sin borrar tokens ni acciones (el admin no lo permite: `PROTECT` y sin permiso de borrar).
- **Revisión en navegador:** 333 páginas, 0 problemas (nuevas: agentes, historial, revocar y el token recién creado). Capturas revisadas (claro y celular).
- **Tests:** 830 pasan (10 nuevos); `ruff` limpio; migración aplicada en la base real; `check --deploy` sin avisos.
