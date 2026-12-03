# 04 · Herramientas del agente (contratos)

> El LLM decide cuándo usar cada herramienta leyendo su *docstring* en `herramientas.py`.
> Por eso el docstring **es parte del prompt**: si lo cambias, cambia el comportamiento del agente.
> Todas las fechas se interpretan en `America/Bogota` cuando no traen zona horaria.

## Resumen

| Herramienta | Acción | ¿Modifica datos? | ¿Reversible? | ¿Requiere confirmación? |
|-------------|--------|------------------|--------------|-------------------------|
| `ver_eventos` | Leer | No | — | No |
| `crear_evento_plan` | Crear | Sí | Sí (se puede borrar) | ✅ Sí |
| `editar_evento` | Modificar | Sí | Parcial (hay que saber el valor anterior) | ✅ Sí |
| `eliminar_evento` | Borrar | Sí | ⚠️ Solo desde la papelera de Google Calendar | ✅ Sí |

---

## `ver_eventos`

Consulta los eventos de los calendarios **Principal** y **Plan IA** en un rango de tiempo.

| Parámetro | Tipo | Obligatorio | Descripción |
|-----------|------|-------------|-------------|
| `fecha_inicio` | str ISO 8601 | Sí | Ej. `2026-12-01T00:00:00` |
| `fecha_fin` | str ISO 8601 | Sí | Ej. `2026-12-01T23:59:59` |

**Devuelve:** JSON ordenado por inicio: `[{id, calendario, titulo, inicio, fin}]`.
Los eventos de todo el día traen solo la fecha (`2026-12-01`).

**Errores:** fecha con formato inválido o fallo de autenticación con Google
(la librería se los devuelve al LLM como `{"error": ...}`).

**Efectos secundarios:** si no existe el calendario "Plan IA", lo crea.

---

## `crear_evento_plan`

Crea un evento en el calendario **Plan IA**. Solo después de que el usuario confirme el plan.

| Parámetro | Tipo | Obligatorio | Descripción |
|-----------|------|-------------|-------------|
| `titulo` | str | Sí | Título del evento |
| `inicio` | str ISO 8601 | Sí | Inicio |
| `fin` | str ISO 8601 | Sí | Fin |
| `descripcion` | str | No | Detalles |
| `color` | str | No | lavanda, salvia, uva, flamenco, banana, mandarina, pavo real, grafito, arandano, albahaca, tomate. Vacío = sin color |
| `recordatorio_min` | int | No | Minutos antes para la notificación. `-1` = recordatorio predeterminado |

**Devuelve:** `"Evento creado: <título> (<inicio>, color …, aviso … min antes)"`.

**Errores:** `"Color desconocido: …"` o `"Error al crear el evento: …"` (no lanza excepciones).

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

**Devuelve:** `"Evento actualizado: <título> (<inicio>)"`.

**Errores:** `"No se indicó ningún cambio."`, `"Color desconocido: …"`,
`"Es un evento de todo el día; indica también nuevo_fin."` o `"Error al editar el evento: …"`.

**Nota:** no permite quitar un color o un recordatorio, solo cambiarlos.

---

## `eliminar_evento`

Elimina un evento. Solo después de que el usuario confirme cuál.

| Parámetro | Tipo | Obligatorio | Descripción |
|-----------|------|-------------|-------------|
| `evento_id` | str | Sí | Id devuelto por `ver_eventos` |
| `calendario` | str | Sí | `Principal` o `Plan IA` |

**Devuelve:** `"Evento eliminado: <título>"` · **Errores:** `"Error al eliminar el evento: …"`.

---

## Funciones de apoyo (no son herramientas del LLM)

| Función | Archivo | Qué hace |
|---------|---------|----------|
| `transcribir(audio, mime)` | `bot.py` | Envía la nota de voz a Gemini y devuelve el texto |
| `obtener_servicio()` | `gcal.py` | Autenticación OAuth con Google Calendar (`token.json`) |
| `calendario_plan()` | `gcal.py` | Busca o crea el calendario "Plan IA" |

## Cómo agregar una herramienta nueva

1. Escribe la función en `herramientas.py` con **type hints** y un docstring claro (qué hace, cuándo usarla, cada parámetro).
2. Atrapa los errores y devuelve un texto entendible para el LLM.
3. Regístrala en la lista `tools=[...]` de `nueva_conversacion()` en `bot.py`.
4. Si modifica datos, agrega la regla de confirmación al prompt.
5. Documéntala aquí, agrega casos a [evals](evals/casos_de_prueba.md) y anótala en el [CHANGELOG](../CHANGELOG.md).
