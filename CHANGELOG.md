# Changelog

Todos los cambios importantes del proyecto. Formato basado en
[Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/).

> En un agente, **cambiar el prompt o el modelo también es un cambio**, aunque no se toque el código:
> anótalo aquí y vuelve a correr los [casos de prueba](docs/evals/casos_de_prueba.md).

Categorías: **Agregado** · **Cambiado** · **Corregido** · **Eliminado** · **Prompt** · **Modelo** · **Documentación**

## [Sin publicar]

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
