# AgentMicrosoft-x-Telegram

Bot puente para conversar desde Telegram con un agente de Microsoft Copilot Studio usando Direct Line.

El proyecto recibe mensajes desde un bot de Telegram, los envía al agente publicado en Copilot Studio mediante el secreto de Direct Line y devuelve la respuesta al mismo chat de Telegram.

## Descripción del repositorio

Integración sencilla entre Telegram y un agente de Microsoft Copilot Studio. Usa Python, Telegram Bot API y Direct Line para exponer un chatbot conversacional que puede montarse después en otras aplicaciones como React, Angular, Astro u otros frontends.

## Cómo funciona

- El usuario escribe al bot de Telegram creado con BotFather.
- El script lee los mensajes usando polling.
- Cada mensaje se envía al agente de Copilot Studio mediante Direct Line.
- La respuesta del agente se formatea para Telegram con `parse_mode` HTML.
- El bot responde en el mismo chat.
- El comando `/reset` reinicia la conversación con el agente.

## Requisitos

- Python 3.10 o superior.
- Un bot de Telegram creado en BotFather.
- Un agente de Microsoft Copilot Studio publicado con Direct Line.
- Un secreto válido de Direct Line.

## Variables de entorno

Copia `.env.example` como `.env` y completa los valores:

```env
DIRECTLINE_SECRET=tu_secreto_directline
TELEGRAM_BOT_TOKEN=tu_token_de_botfather
COPILOT_USER_ID=luis
```

`DIRECTLINE_SECRET` es el secreto del canal Direct Line del agente.

`TELEGRAM_BOT_TOKEN` es el token del bot creado con BotFather.

`COPILOT_USER_ID` es un identificador base para el usuario enviado a Copilot. El script le agrega el `chat_id` de Telegram.

## Instalación

Crear entorno virtual:

```bash
python -m venv .venv
```

Activar entorno en Git Bash:

```bash
source .venv/Scripts/activate
```

Instalar dependencias:

```bash
pip install -r requirements.txt
```

## Ejecución

```bash
python telegram_haze_bot.py
```

También puedes ejecutarlo sin activar el entorno:

```bash
.venv/Scripts/python telegram_haze_bot.py
```

## Comandos

`/reset`

Reinicia la conversación actual con el agente de Copilot Studio.

## Notas sobre autenticación

Este proyecto está pensado para un agente de Copilot Studio expuesto mediante Direct Line usando secreto.

Si el agente requiere autenticación Microsoft interactiva, el flujo necesita un token válido de Microsoft y una integración de autenticación adicional. Para este caso se usa el secreto de Direct Line para permitir que el agente sea consumido por apps externas como Telegram, React, Angular o Astro.

## Formato de respuesta

El bot envía mensajes a Telegram con:

```python
parse_mode = "HTML"
```

Por eso se recomienda que las instrucciones internas del agente usen solo HTML compatible con Telegram, especialmente etiquetas simples como `<b>` y `</b>`.

## Seguridad

No subas `.env` al repositorio.

Si un token de Telegram o secreto de Direct Line se expone accidentalmente, revócalo y genera uno nuevo.
