# 04 · Herramientas del agente (contratos)

> El LLM decide cuándo usar cada herramienta leyendo su *docstring* en `herramientas.py`.
> Por eso el docstring **es parte del prompt**: si lo cambias, cambia el comportamiento del agente.
> Todas las fechas se interpretan en `America/Bogota` cuando no traen zona horaria.

## Resumen

| Herramienta | Acción | ¿Modifica datos? | ¿Reversible? | ¿Requiere confirmación? |
|-------------|--------|------------------|--------------|-------------------------|
| `ver_eventos` | Leer | No | — | No |
| `crear_evento_plan` | Crear (y enviar invitaciones) | Sí | Evento sí; ⚠️ el correo de invitación ya enviado no | ✅ Sí |
| `editar_evento` | Modificar | Sí | Parcial (hay que saber el valor anterior) | ✅ Sí |
| `eliminar_evento` | Borrar | Sí | ⚠️ Solo desde la papelera de Google Calendar | ✅ Sí |
| `ver_proyectos` | Leer la hoja de proyectos | No | — | No |
| `guardar_proyecto` | Crear/actualizar un proyecto en la hoja | Sí | Sí (se edita en la hoja) | ✅ Sí |
| `horas_libres` | Calcular huecos de la semana | No | — | No |
| `proponer_plan_semanal` | Ubicar bloques (sin crearlos) | No | — | No |
| `agendar_plan` | Crear los bloques de un plan | Sí | Sí (se pueden borrar) | ✅ Sí |
| `avance_proyectos` | Sumar horas agendadas por proyecto | No | — | No |
| `crear_tarea` | Crear un recordatorio en Google Tasks | Sí | Sí | No, si la petición es clara (no toca el calendario) |
| `ver_tareas` | Listar tareas | No | — | No |
| `completar_tarea` | Marcar una tarea como hecha | Sí | Sí (desmarcar en la app) | No |
| `eliminar_tarea` | Borrar una tarea | Sí | ⚠️ No por la API | ✅ Sí |

---

## `ver_eventos`

Consulta los eventos de los calendarios **Principal** y **Plan IA** en un rango de tiempo.

| Parámetro | Tipo | Obligatorio | Descripción |
|-----------|------|-------------|-------------|
| `fecha_inicio` | str ISO 8601 | Sí | Ej. `2026-12-01T00:00:00` |
| `fecha_fin` | str ISO 8601 | Sí | Ej. `2026-12-01T23:59:59` |

**Devuelve:** JSON ordenado por inicio: `[{id, calendario, titulo, inicio, fin, invitados?, meet?}]`.
`invitados` y `meet` solo aparecen si el evento tiene asistentes o enlace de Google Meet.
Los eventos de todo el día traen solo la fecha (`2026-12-01`).

**Errores:** fecha con formato inválido o fallo de autenticación con Google
(la librería se los devuelve al LLM como `{"error": ...}`).

**Efectos secundarios:** si no existe el calendario "Plan IA", lo crea.

---

## `crear_evento_plan`

Crea un evento en el calendario **Plan IA**. Si lleva `invitados`, es una **reunión virtual**: se crea en el
calendario **Principal** con un enlace de **Google Meet**, y Google envía la invitación (con el enlace) a cada invitado.
Solo después de que el usuario confirme el plan y los correos exactos.

| Parámetro | Tipo | Obligatorio | Descripción |
|-----------|------|-------------|-------------|
| `titulo` | str | Sí | Título del evento |
| `inicio` | str ISO 8601 | Sí | Inicio |
| `fin` | str ISO 8601 | Sí | Fin |
| `descripcion` | str | No | Detalles |
| `color` | str | No | lavanda, salvia, uva, flamenco, banana, mandarina, pavo real, grafito, arandano, albahaca, tomate. Vacío = sin color |
| `recordatorio_min` | int | No | Minutos antes para la notificación. `-1` = recordatorio predeterminado |
| `invitados` | str | No | Correos separados por comas, `;` o espacios. Se quitan repetidos y se pasan a minúsculas |

**Devuelve:** `"Evento creado: <título> (<inicio>, color …, aviso … min antes, calendario Principal, invitación enviada a: …, Meet: https://meet.google.com/…)"`.
Si Google aún no terminó de crear el enlace, dice "Meet: se está generando".

**Errores:** `"Color desconocido: …"`, `"Correos inválidos: …"` (no crea nada) o `"Error al crear el evento: …"` (no lanza excepciones).

**Por qué las reuniones van al Principal:** si se crearan en "Plan IA", la invitación les llegaría a
los invitados desde la dirección técnica de ese calendario (`…@group.calendar.google.com`) y no desde tu correo.

---

## `editar_evento`

Modifica un evento existente. Lo que se deja vacío no cambia.

| Parámetro | Tipo | Obligatorio | Descripción |
|-----------|------|-------------|-------------|
| `evento_id` | str | Sí | Id devuelto por `ver_eventos` |
| `calendario` | str | Sí | `Principal` o `Plan IA` |
| `nuevo_titulo` | str | No | |
| `nuevo_inicio` | str ISO 8601 | No | Si se da sin `nuevo_fin`, conserva la duración original |
| `nuevo_fin` | str ISO 8601 | No | |
| `nueva_descripcion` | str | No | |
| `nuevo_color` | str | No | Mismos colores que al crear |
| `nuevo_recordatorio_min` | int | No | `-1` = no cambiar |
| `agregar_invitados` | str | No | Correos que se suman a los invitados actuales; reciben la invitación. Si el evento no tiene Meet, se le agrega |
| `agregar_meet` | bool | No | `True` = añadir enlace de Google Meet a un evento que no lo tiene |

**Devuelve:** `"Evento actualizado: <título> (<inicio>)"`.

**Errores:** `"No se indicó ningún cambio."`, `"Color desconocido: …"`,
`"Es un evento de todo el día; indica también nuevo_fin."` o `"Error al editar el evento: …"`.

**Notificaciones:** si el evento tiene invitados, **cualquier cambio** (hora, título…) les llega por correo.

**Nota:** no permite quitar un color, un recordatorio ni un invitado, solo cambiarlos o agregarlos.

---

## `eliminar_evento`

Elimina un evento. Solo después de que el usuario confirme cuál.

| Parámetro | Tipo | Obligatorio | Descripción |
|-----------|------|-------------|-------------|
| `evento_id` | str | Sí | Id devuelto por `ver_eventos` |
| `calendario` | str | Sí | `Principal` o `Plan IA` |

**Devuelve:** `"Evento eliminado: <título>"` (y `"se notificó la cancelación a los invitados"` si tenía) · **Errores:** `"Error al eliminar el evento: …"`.

Si el evento tenía invitados, Google les envía la **cancelación por correo**.

---

## Herramientas de planificación (`planning.py`)

| Herramienta | Parámetros | Devuelve |
|-------------|-----------|----------|
| `ver_proyectos` | — | JSON con la URL de la hoja y cada proyecto con `sugerencia_horas_semana`, `semanas_hasta_limite` y `fecha_limite_vencida` |
| `guardar_proyecto` | `nombre` (obligatorio), `prioridad`, `fecha_limite`, `horas_restantes`, `max_horas_semana`, `preferencia`, `bloque_min`, `color`, `activo`, `notas` | "Proyecto creado/actualizado". Solo cambia los campos indicados; valida prioridad, fecha, preferencia, color y tamaño de bloque |
| `horas_libres` | `fecha_inicio` | JSON con el total de horas libres y los huecos por día (7 días) |
| `proponer_plan_semanal` | `fecha_inicio`, `asignacion` (JSON `{"Proyecto": horas}`) | JSON con `plan_id`, horas por proyecto, `horas_sin_ubicar` y los bloques. **No crea nada** |
| `agendar_plan` | `plan_id` | Crea los bloques en "Plan IA" con el proyecto en `extendedProperties`. Re-verifica cada hueco y no agenda dos veces el mismo plan |
| `avance_proyectos` | `fecha_inicio`, `fecha_fin` | Horas agendadas por proyecto y cuántas ya pasaron |

**Cómo se ubican los bloques:** proyectos ordenados por prioridad y fecha límite; para cada uno se
reparten los bloques alternando días, en pasadas de más a menos exigente: bloque completo en el horario
preferido → bloque completo en cualquier horario → pedazos más cortos (mínimo 30 min). Lo que no cabe
se reporta en `horas_sin_ubicar`.

## Herramientas de recordatorios (`tareas.py`)

| Herramienta | Parámetros | Devuelve |
|-------------|-----------|----------|
| `crear_tarea` | `titulo` (obligatorio), `fecha` AAAA-MM-DD, `hora` HH:MM, `notas` | "Tarea creada…". Con hora (requiere fecha): la agrega al título y programa un aviso por Telegram; si la hora ya pasó, no programa el aviso |
| `ver_tareas` | `hasta_fecha`, `incluir_completadas` | JSON `[{id, titulo, fecha?, notas?, completada?, aviso_telegram?}]` ordenado por fecha |
| `completar_tarea` | `tarea_id` | "Tarea completada: …" (cancela su aviso por Telegram) |
| `eliminar_tarea` | `tarea_id` | "Tarea eliminada: …" (cancela su aviso por Telegram) |

Todas usan la lista principal **"Mis tareas"** (`@default`).

## Funciones de apoyo (no son herramientas del LLM)

| Función | Archivo | Qué hace |
|---------|---------|----------|
| `transcribir(audio, mime)` | `bot.py` | Envía la nota de voz a Gemini y devuelve el texto |
| `obtener_servicio()` | `gcal.py` | Autenticación OAuth con Google Calendar (`token.json`) |
| `calendario_plan()` | `gcal.py` | Busca o crea el calendario "Plan IA" |
| `solicitud_meet()` | `gcal.py` | Arma la petición para que Google cree el enlace de Meet (`requestId` único) |
| `enlace_meet(evento)` | `gcal.py` | Extrae el enlace de Meet de un evento |

### Cómo se crea el enlace de Meet

La API de Calendar no recibe un enlace: recibe una **solicitud** (`conferenceData.createRequest`)
y Google genera la sala. Para que la tenga en cuenta hay que enviar `conferenceDataVersion=1`; sin ese
parámetro Google ignora la solicitud en silencio. El permiso `auth/calendar` que ya usa el bot es suficiente.

## Cómo agregar una herramienta nueva

1. Escribe la función en `herramientas.py` con **type hints** y un docstring claro (qué hace, cuándo usarla, cada parámetro).
2. Atrapa los errores y devuelve un texto entendible para el LLM.
3. Regístrala en la lista `HERRAMIENTAS` de `bot.py`. Usa solo tipos simples (`str`, `int`, `float`, `bool`) y una sección `Args:`
   en el docstring: `llm.py` los convierte al esquema JSON que leen los proveedores con formato OpenAI.
4. Si modifica datos, agrega la regla de confirmación al prompt.
5. Documéntala aquí, agrega casos a [evals](evals/casos_de_prueba.md) y anótala en el [CHANGELOG](../CHANGELOG.md).
