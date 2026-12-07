# 00 · Ficha del agente — Agenda Bot

> Resumen de media página. Si cambias algo de esta ficha (modelo, herramientas, permisos),
> anótalo en el [CHANGELOG](../CHANGELOG.md).

| Campo | Valor |
|-------|-------|
| **Nombre** | Agenda Bot |
| **Versión** | 0.3.0 |
| **Objetivo** | Organizar la agenda personal desde Telegram: proponer planes sin choques de horario y registrarlos en Google Calendar |
| **Usuario** | Una sola persona (definida por `ALLOWED_USER_ID`); los demás mensajes se ignoran |
| **Interfaz** | Telegram: texto y notas de voz |
| **Modelo (LLM)** | Intercambiable con `LLM_PROVEEDOR` / `LLM_MODELO` ([ADR-006](decisiones/ADR-006-capa-llm-multiproveedor.md)). Por defecto Gemini `gemini-3.5-flash-lite` |
| **Otros modelos** | Ninguno aparte: el mismo Gemini transcribe las notas de voz |
| **Herramientas** | Calendario: `ver_eventos`, `crear_evento_plan`, `editar_evento`, `eliminar_evento` · Planificación: `ver_proyectos`, `guardar_proyecto`, `horas_libres`, `proponer_plan_semanal`, `agendar_plan`, `avance_proyectos` · Recordatorios: `crear_tarea`, `ver_tareas`, `completar_tarea`, `eliminar_tarea` → [contratos](04_HERRAMIENTAS.md) |
| **Datos que lee** | Eventos de los calendarios "Principal" y "Plan IA" |
| **Datos que modifica** | Eventos de "Plan IA" (crear/editar/borrar) y de "Principal" (reuniones con invitados; editar/borrar, con confirmación) |
| **Envía correos** | Sí, a través de Google Calendar: invitaciones, cambios y cancelaciones de reuniones con invitados |
| **Memoria** | Historial de la conversación en RAM; se borra con `/nuevo`, al reiniciar el bot o tras 30 min sin mensajes (`INACTIVIDAD_MIN`) |
| **Prompt** | [prompts/agenda_v7.md](../prompts/agenda_v7.md) |
| **Datos de proyectos** | Hoja de Google Sheets "Agenda Bot - Proyectos", creada por el bot (permiso `drive.file`) |

## Patrones agénticos

| Patrón | Estado |
|--------|--------|
| Tool Use | ✅ Patrón principal |
| Planning | ✅ Planificación semanal por proyectos: el código calcula horas y huecos, el LLM recomienda y ajusta contigo ([ADR-007](decisiones/ADR-007-planificacion-semanal.md)) |
| Reflection | ❌ La revisión la hace el usuario al confirmar |
| Multi-agent | ❌ Un solo agente |

**Nivel de autonomía:** consulta por su cuenta; **propone y pide permiso** antes de cambiar el calendario.

## Puede / no puede

| ✅ Puede | ❌ No debe |
|----------|-----------|
| Consultar eventos en cualquier rango de fechas | Crear, editar o borrar sin confirmación explícita |
| Proponer planes dentro de 8:00–20:00 (fuera del almuerzo 12:30–13:30) cuando busca un hueco | Negarse a una hora concreta pedida fuera de ese horario |
| Crear eventos en "Plan IA" con color y recordatorio | Borrar varios eventos sin listarlos antes |
| Agendar reuniones virtuales con Google Meet e invitar personas por correo |
| Crear recordatorios sueltos en Google Tasks ("llamar a Juan mañana"), con aviso por Telegram a la hora indicada | Crear bloques de calendario para simples pendientes | Inventar o completar un correo que no se le dio |
| Editar o eliminar eventos tras confirmación | Responder a otros usuarios de Telegram |

## Limitaciones conocidas

- La confirmación antes de actuar está definida en el **prompt**; depende de que el modelo la respete.
- La memoria se pierde al reiniciar el bot o tras 30 minutos de inactividad (una propuesta pendiente hay que repetirla).
- Solo entiende notas de voz de Telegram (no archivos de audio adjuntos ni imágenes).
- Funciona mientras el computador donde corre esté encendido; los avisos de recordatorios llegan atrasados si el bot estaba apagado.
- Zona horaria fija: `America/Bogota`.
