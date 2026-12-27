# Agentes de IA

Un agente de IA como **Claude Code** puede consultar Bodega y, si se le permite, anotar cosas, sin poder borrar nada. Se le habla en lenguaje natural: «¿dónde tengo ESP32?», «¿qué me falta para el riego?», «anota que se quemó un relé».

## Tokens

El agente entra con un **token**, que se crea en **Config › Agentes de IA** (solo para el personal administrador). Hay dos tipos:

- **Solo lectura**: busca, ve fichas, ubicaciones, por comprar, pedidos, etiquetas, proyectos, la bitácora y esta ayuda. Filtra componentes y proyectos por el nombre de una etiqueta («¿qué tengo con wifi?»).
- **Lectura, crear y editar**: además, anota por comprar, escribe en la bitácora de un proyecto y ajusta cantidades con su motivo y una nota. **Nunca elimina.**

El token se muestra **una sola vez** al crearlo: guárdelo en el archivo que dice `mcp_bodega/README.md`, no lo pegue en una conversación. Si se pierde o ya no se usa, **revóquelo**: deja de servir al instante. Use un token por equipo (uno para el M720q, otro para el notebook) para distinguirlos y revocar uno sin tocar el otro.

## Historial

**Config › Agentes de IA › Historial** muestra cada llamada de cada agente, también las rechazadas: cuándo, qué herramienta, qué pidió, el resultado y desde qué equipo. De las llamadas sin un token válido no se guarda lo que enviaron, y se anotan hasta 20 por minuto desde cada equipo. Lo que un agente cambia queda además en la auditoría a nombre de quien creó el token.

## Cuidados

- Un agente se puede equivocar: pídale que diga qué va a cambiar antes de hacerlo, y revise el historial.
- Lo que escribe en la bitácora nunca queda publicable: eso lo decide usted.
- Bodega no tiene HTTPS en la red de la casa: un token usado desde el notebook viaja sin cifrar por el WiFi. Prefiera solo lectura ahí, y escritura solo en el M720q.
- Hay un límite de llamadas por minuto, para que un agente en un bucle no sature el equipo.
