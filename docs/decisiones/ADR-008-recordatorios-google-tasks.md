# ADR-008 · Recordatorios sueltos en Google Tasks

- **Fecha:** 2026-12-06
- **Estado:** Aceptada · Complementada por [ADR-009](ADR-009-avisos-telegram.md) (aviso a la hora por Telegram)

## Contexto
El usuario quería recordatorios que no ocupan un bloque de tiempo ("llamar mañana a Juan",
"escribirle a la profe"). Crearlos como eventos llenaba el calendario de bloques falsos.

## Decisión
Guardarlos como **tareas en Google Tasks** (lista "Mis tareas"), con `tareas.py`:
`crear_tarea`, `ver_tareas`, `completar_tarea`, `eliminar_tarea`. Se ven en Google Calendar y en la
app Google Tasks, que es la que notifica. Crear una tarea clara no requiere confirmación (no toca el
calendario y se deshace fácil); eliminar sí.

## Alternativas consideradas
| Opción | A favor | En contra |
|--------|---------|-----------|
| Google Tasks (elegida) | Integrado con Google; notifica desde la app aunque el bot esté apagado | La API solo guarda el día, no la hora |
| Mensaje del bot por Telegram a la hora exacta | Hora exacta | Solo avisa si el bot está encendido; hay que guardar y reprogramar los avisos |
| Evento corto con recordatorio | Ya existía | Ocupa el calendario y bloquea huecos de la planificación |

## Consecuencias
- ✅ Separación clara: bloques de tiempo → Calendar; pendientes → Tasks.
- ⚠️ Si se da una hora, va en el título; la notificación depende de la app Google Tasks.
- ⚠️ Nuevo permiso `auth/tasks`: hay que volver a autorizar.
- 🔁 Si se necesita hora exacta: agregar un aviso por Telegram (JobQueue) como complemento.
