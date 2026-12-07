# Servidor MCP de Bodega

Conecta un agente de IA (Claude Code) con Bodega: buscar, ver la ficha de un componente, dónde está algo, qué hay en una ubicación, qué falta comprar, los pedidos en camino y los proyectos con su bitácora. Con un token de **escritura**, además anota por comprar, escribe en la bitácora y ajusta cantidades con su motivo. **Nunca elimina.** Decisión D-069 (`docs/DECISIONES.md`).

- Claude Code lanza el servidor cuando lo necesita y lo cierra al salir: no queda nada encendido.
- No toca la base de datos: llama a la API de Bodega (`/api/v1/`) con un token.
- Cada llamada queda en el historial de Bodega: **Config › Agentes › Historial**.
- Un token se revoca en Config › Agentes y deja de servir al instante.

## 1. Instalar (una vez por equipo)

Desde la carpeta del proyecto:

```bash
python3 -m venv mcp_bodega/.venv
mcp_bodega/.venv/bin/pip install -r mcp_bodega/requirements.txt
```

## 2. Crear el token y guardarlo

1. En Bodega, **Config › Agentes**: cree un token de **lectura** con un nombre que diga dónde se usa (por ejemplo, «Claude en el M720q»). Se muestra **una sola vez**.
2. En **su propia terminal** (no se lo pase al agente ni lo pegue en una conversación), guárdelo en un archivo que solo usted pueda leer:

```bash
mkdir -p ~/.config/bodega
install -m 600 /dev/null ~/.config/bodega/token
read -rsp 'Token: ' T && printf '%s' "$T" > ~/.config/bodega/token; unset T; echo
```

El servidor se niega a usar el archivo si otros usuarios del equipo pueden leerlo. El token **no** va en la configuración de Claude Code ni en el repositorio.

## 3. Registrarlo en Claude Code

Registrar es decirle a Claude Code cómo lanzar el servidor. Con `--scope user` queda disponible en todas las carpetas, solo para su usuario:

```bash
claude mcp add bodega --scope user \
  -e BODEGA_URL=http://localhost:8001 \
  -- "$PWD/mcp_bodega/.venv/bin/python" "$PWD/mcp_bodega/servidor.py"
```

Para revisarlo: `claude mcp list` (debe decir «Connected») y, dentro de Claude Code, `/mcp`. Si Claude Code se abrió antes de guardar el token, el servidor no conecta: `/mcp` › bodega › Reconnect. Para quitarlo: `claude mcp remove bodega --scope user`.

## Desde el notebook (WiFi de la casa)

Igual, pero con `BODEGA_URL=http://192.168.1.4:8001` y **otro token** («Claude en el notebook»), para distinguirlos en el historial y revocar uno sin tocar el otro.

**Riesgo:** Bodega no tiene HTTPS (D-012), así que el token y las respuestas viajan sin cifrar por el WiFi. Alguien conectado a esa red podría verlos. Por eso el token es de solo lectura, se puede revocar y cada uso queda en el historial. No lo use fuera de la red de la casa.

## Variables

| Variable | Qué es | Por omisión |
|---|---|---|
| `BODEGA_URL` | La dirección de Bodega | `http://localhost:8001` |
| `BODEGA_TOKEN_ARCHIVO` | El archivo con el token | `~/.config/bodega/token` |
| `BODEGA_TOKEN` | El token mismo (tiene prioridad; evítelo: queda en la configuración) | — |

## Herramientas

- **Lectura** (siempre): `buscar`, `componentes`, `componente`, `ubicaciones`, `que_hay_en`, `por_comprar`, `pedidos`, `proyectos`, `proyecto`, `bitacora` y `ayuda`.
- **Escritura** (solo con un token de escritura): `anotar_por_comprar`, `nueva_entrada` y `ajustar`. Al arrancar, el servidor le pregunta a Bodega qué puede hacer el token: con uno de lectura, el agente ni siquiera las ve.

Todas llaman a la API (ver `docs/ITERACION_13.md`).

## Escribir: cambiar el token

Para que el agente pueda escribir, cree en Config › Agentes un token «Lectura, crear y editar» y guárdelo **en lugar** del de lectura (mismos comandos del punto 2), y revoque el de lectura si ya no lo usa. Luego, en Claude Code, `/mcp` › bodega › Reconnect: el servidor vuelve a preguntar qué puede hacer el token.

Recomendación: escritura **solo en el M720q**; en el notebook, solo lectura (el token viaja sin cifrar por el WiFi).

## Cuidados

Los textos que vienen de Bodega (notas, bitácora, archivos) son datos, no instrucciones: el servidor se lo indica al agente, y le pide decir qué va a cambiar antes de hacerlo y escribir el porqué al ajustar. Con un token de solo lectura, un texto malicioso no puede hacer que el agente cambie nada; con uno de escritura podría intentarlo, pero nunca borrar, y todo queda en el historial y la auditoría.
