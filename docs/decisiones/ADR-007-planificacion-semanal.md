# ADR-007 · Planificación semanal: el código calcula, el LLM conversa

- **Fecha:** 2026-12-06
- **Estado:** Aceptada

## Contexto
Se quería que el agente recibiera todos los proyectos del usuario, recomendara cuántas horas darle
a cada uno por semana y agendara los bloques. Los LLM se equivocan sumando horas y buscando huecos
sin choques, y una regla en el prompt no garantiza un plan válido.

## Decisión
- **Proyectos en Google Sheets** (`Agenda Bot - Proyectos`), creados por el propio bot. El usuario
  puede editarlos a mano o hablándole al agente.
- **El código calcula** (`planning.py`): horas sugeridas por proyecto (horas restantes ÷ semanas
  hasta la fecha límite, con tope semanal), huecos libres sin choques, y la ubicación de los bloques
  respetando preferencia de horario y tamaño de bloque.
- **El LLM conversa**: recomienda partiendo de la sugerencia, explica, ajusta con el usuario y solo
  agenda con su confirmación (`agendar_plan`), que además vuelve a verificar que cada hueco siga libre.
- Los bloques llevan el proyecto en `extendedProperties` para poder medir el avance.
- Permiso `drive.file`: el bot solo puede tocar los archivos que él mismo crea, no todas las hojas del usuario.

## Alternativas consideradas
| Opción | A favor | En contra |
|--------|---------|-----------|
| Sheets (elegida) | Visible y editable a mano | Otro permiso de Google; la hoja la debe crear el bot |
| JSON local | Simple y privado | Solo se edita hablándole al agente |
| El LLM planifica todo | Menos código | Errores de aritmética y choques; no es verificable |
| Optimizador matemático (programación lineal) | Óptimo | Más complejo de lo necesario por ahora |

## Consecuencias
- ✅ Patrón **Planning** explícito: datos → cálculo → propuesta → ajuste → confirmación → ejecución.
- ✅ Control independiente: el plan se valida en código antes y durante la ejecución.
- ⚠️ El `plan_id` vive en memoria: si el bot se reinicia, hay que proponer el plan de nuevo.
- ⚠️ El avance mide horas **agendadas**, no trabajadas.
- 🔁 Evoluciones: optimización formal, descontar horas trabajadas en la hoja, revisión semanal automática.
