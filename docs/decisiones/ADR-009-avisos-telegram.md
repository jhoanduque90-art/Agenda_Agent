# ADR-009 · Avisos a la hora exacta por Telegram

- **Fecha:** 2026-12-06
- **Estado:** Aceptada · Complementa [ADR-008](ADR-008-recordatorios-google-tasks.md)

## Contexto
La API de Google Tasks descarta la hora de vencimiento (solo guarda el día), así que una tarea
creada por el bot no puede avisar a una hora exacta. El usuario quería "llamar a Juan mañana a las 10"
con aviso a las 10.

## Decisión
Cuando una tarea tiene hora, además de crearla en Google Tasks el bot programa un **aviso por Telegram**
(`avisos.py`):
- Se guarda en `avisos.json` (local, fuera de git) para sobrevivir a reinicios.
- Un ciclo en segundo plano (`asyncio`, arrancado con `post_init`) revisa cada 30 s y envía los vencidos.
- Si el bot estaba apagado, el aviso llega al encenderlo, marcado como atrasado.
- No avisa si la tarea ya está completada; completar o eliminar la tarea cancela el aviso.
- Si el envío falla, se reintenta en la siguiente revisión.

## Alternativas consideradas
| Opción | A favor | En contra |
|--------|---------|-----------|
| Ciclo propio con asyncio (elegida) | Sin dependencias nuevas; fácil de entender | Precisión de ±30 s |
| JobQueue de python-telegram-bot | Programación exacta | Dependencia extra (APScheduler) y hay que reprogramar al reiniciar igual |
| Evento corto en el calendario | Notifica aunque el bot esté apagado | Llena el calendario de bloques falsos |

## Consecuencias
- ✅ Hora exacta sin depender de la API de Tasks.
- ⚠️ El aviso solo llega mientras el bot está encendido (o al encenderlo, atrasado).
- ⚠️ Cambiar la hora de una tarea desde la app de Google no mueve el aviso del bot.
- 🔁 Herramienta para reprogramar o cancelar avisos; ejecutar el bot como servicio para que no se pierdan.
