# Changelog

Todos los cambios importantes del proyecto. Formato basado en
[Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/).

> En un agente, **cambiar el prompt o el modelo también es un cambio**, aunque no se toque el código:
> anótalo aquí y vuelve a correr los [casos de prueba](docs/evals/casos_de_prueba.md).

Categorías: **Agregado** · **Cambiado** · **Corregido** · **Eliminado** · **Prompt** · **Modelo** · **Documentación**

## [Sin publicar]

### Agregado
- **Recordatorios sueltos en Google Tasks** (`tareas.py`, [ADR-008](docs/decisiones/ADR-008-recordatorios-google-tasks.md)):
  `crear_tarea`, `ver_tareas`, `completar_tarea`, `eliminar_tarea`.

- **Avisos por Telegram a la hora exacta** de un recordatorio (`avisos.py`, [ADR-009](docs/decisiones/ADR-009-avisos-telegram.md)):
  se guardan en `avisos.json`, se revisan cada 30 s, llegan atrasados si el bot estaba apagado y se
  cancelan al completar o eliminar la tarea.

### Cambiado
- Nuevo permiso de Google `auth/tasks`: hay que volver a autorizar (borrar `token.json` y `python gcal.py`).

### Prompt
- v6: distinguir pendientes (Tasks) de bloques de tiempo (Calendar) ([prompts/agenda_v6.md](prompts/agenda_v6.md)).
- v7: aviso por Telegram cuando el recordatorio tiene hora ([prompts/agenda_v7.md](prompts/agenda_v7.md)).

## [0.9.0] - 2026-12-06

### Agregado
- **Planificación semanal por proyectos** (`planning.py`, [ADR-007](docs/decisiones/ADR-007-planificacion-semanal.md)):
  proyectos en Google Sheets, horas sugeridas calculadas en código, huecos libres sin choques,
  reparto de bloques por preferencia y tamaño, confirmación y agendado con re-verificación.
- Herramientas `ver_proyectos`, `guardar_proyecto`, `horas_libres`, `proponer_plan_semanal`,
  `agendar_plan` y `avance_proyectos`.
- Horario de planificación configurable en `.env` (`PLAN_DIAS`, `PLAN_INICIO`, `PLAN_FIN`, `PLAN_ALMUERZO`).

### Cambiado
- Nuevo permiso de Google `drive.file` (solo archivos creados por el bot). Hay que volver a autorizar.
- `python gcal.py` ahora solo autoriza y prepara el calendario y la hoja; ya no crea un evento de prueba.

### Corregido
- Respuestas perdidas por el límite de mensajes de Telegram (`RetryAfter`): ahora el bot espera y reintenta; también reintenta ante errores de red pasajeros.
- Respuestas de más de 4096 caracteres: se dividen en varios mensajes.
- Manejador de errores: un error se registra en una línea en vez de un bloque largo.
- Los mensajes editados en Telegram ya no producen error.
- Rutas absolutas para `token.json` y `credentials.json` (el bot funciona aunque se inicie desde otra carpeta).
- Si falta la autorización o venció, el bot avisa en lugar de quedarse esperando un navegador.

### Prompt
- v5: reglas del flujo de planificación ([prompts/agenda_v5.md](prompts/agenda_v5.md)).

## [0.8.0] - 2026-12-03

### Prompt
- v4 ([prompts/agenda_v4.md](prompts/agenda_v4.md)):
  - El horario 8:00–20:00 pasa a ser una preferencia para buscar huecos; si el usuario da una hora
    concreta, se respeta. Antes Nemotron se negaba a agendar fuera de ese rango aunque se le insistiera.
  - Respuestas en texto plano (Telegram mostraba los `**`).
  - El enlace de Meet se escribe completo al consultar la agenda.

## [0.7.0] - 2026-12-03

### Agregado
- Conversación nueva automática tras **30 minutos sin mensajes** (`INACTIVIDAD_MIN` en `.env`,
  `0` = desactivado). El bot avisa con 🔄. Reduce los tokens que se reenvían en cada mensaje.

### Corregido
- Ya no se crea una conversación descartada en cada mensaje (`setdefault`).

## [0.6.0] - 2026-12-03

### Agregado
- `llm.py`: capa para cambiar de proveedor de LLM desde `.env` (`LLM_PROVEEDOR`, `LLM_MODELO`,
  `LLM_API_KEY`, `LLM_BASE_URL`). Soporta Gemini nativo y cualquier servicio con formato OpenAI
  (OpenAI, Ollama, OpenRouter, Gemini). Ver [ADR-006](docs/decisiones/ADR-006-capa-llm-multiproveedor.md).
- Ciclo de herramientas propio y generación automática de esquemas JSON desde los docstrings.
- Dependencia opcional `openai`.

### Cambiado
- `bot.py` ya no usa `google-genai` directamente; los mensajes de error hablan del "modelo de IA".
- La transcripción de voz se movió a `llm.py` (sigue usando Gemini; opcional `TRANSCRIPCION_MODELO`).

## [0.5.0] - 2026-12-03

### Agregado
- Enlace de **Google Meet** automático en las reuniones con invitados (llega en la invitación).
- `agregar_meet` en `editar_evento` para añadir Meet a un evento existente; al agregar invitados
  a un evento sin Meet, se añade solo.
- `ver_eventos` muestra el enlace de Meet de cada evento.

### Prompt
- v3: las reuniones son virtuales con Meet y el bot comparte el enlace tras crearlas
  ([prompts/agenda_v3.md](prompts/agenda_v3.md)).

## [0.4.0] - 2026-12-02

### Agregado
- Reuniones con invitados por correo: parámetro `invitados` en `crear_evento_plan` y
  `agregar_invitados` en `editar_evento`. Google envía la invitación a cada correo.
- Validación de correos en código: si alguno es inválido no se crea ni se modifica nada.
- `ver_eventos` muestra los invitados de cada evento.

### Cambiado
- Las reuniones con invitados se crean en el calendario **Principal** (la invitación sale de tu correo).
- Editar o eliminar un evento con invitados les envía la actualización o la cancelación por correo.

### Prompt
- v2: reglas para reuniones con invitados, confirmación de la lista de correos y cuidado con los
  correos dictados por voz ([prompts/agenda_v2.md](prompts/agenda_v2.md)).

### Documentación
- README, ficha del agente, contrato de herramientas, riesgos y permisos, decisiones (ADR),
  casos de prueba, prompt versionado y este CHANGELOG.

## [0.3.0] - 2026-12-02

### Documentación
- Diagrama del flujo agéntico y manual de usuario.
- Manual reescrito para cualquier usuario; documentos internos fuera del repositorio.

## [0.2.0] - 2026-12-01

### Agregado
- Recordatorios por evento (`recordatorio_min`, `nuevo_recordatorio_min`).
- Colores por categoría (`color`, `nuevo_color`).

### Prompt
- Guía de colores por categoría y reglas para recordatorios.

## [0.1.0] - 2026-12-01

### Agregado
- Bot de Telegram con texto y notas de voz (transcripción con Gemini).
- Herramientas `ver_eventos`, `crear_evento_plan`, `editar_evento` y `eliminar_evento` sobre Google Calendar.
- Confirmación del usuario antes de crear, editar o eliminar (regla del prompt).
- Calendario aparte "Plan IA" para los eventos del agente.

### Modelo
- `gemini-3.5-flash-lite` (configurable con `GEMINI_MODEL`).
