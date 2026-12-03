# ADR-004 · Confirmación humana antes de modificar el calendario

- **Fecha:** 2026-12-01
- **Estado:** Aceptada

## Contexto
El agente toma decisiones con un LLM que puede malinterpretar fechas, sobre todo en audios
transcritos. Crear, mover o borrar eventos sin revisión podía causar errores difíciles de notar.

## Decisión
Patrón **humano en el ciclo**: el agente consulta libremente, pero antes de crear, editar o
eliminar **propone** el cambio y espera un "sí". Hoy la regla está en el **prompt** del sistema.

## Alternativas consideradas
| Opción | A favor | En contra |
|--------|---------|-----------|
| Regla en el prompt (elegida) | Inmediata, sin código extra | Depende de que el modelo obedezca |
| Confirmación verificada en código (acción pendiente + "sí") | Garantía real | Más código y estado que manejar |
| Botones de Telegram ✅/❌ | Cómodo y explícito | Más código |
| Sin confirmación (autónomo) | Más rápido | Riesgo alto de errores en el calendario |

## Consecuencias
- ✅ El usuario actúa como "revisor" del plan, en lugar de un paso de *Reflection* automático.
- ⚠️ No es una garantía técnica.
- 🔁 Evolución natural: pasar la confirmación al código y medirla con los casos de prueba.
