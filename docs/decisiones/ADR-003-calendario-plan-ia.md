# ADR-003 · Calendario aparte "Plan IA" para los eventos del agente

- **Fecha:** 2026-12-01
- **Estado:** Aceptada

## Contexto
Un error del agente no debía ensuciar ni dañar el calendario personal, y tenía que ser fácil
distinguir lo que agendó el agente de lo que agendó la persona.

## Decisión
El agente **crea** todos sus eventos en un calendario llamado **"Plan IA"** (lo crea si no existe),
pero **lee** también el calendario Principal para evitar choques.

## Alternativas consideradas
| Opción | A favor | En contra |
|--------|---------|-----------|
| Calendario aparte (elegida) | Aísla errores; se puede ocultar o borrar entero; se distingue a simple vista | Un calendario más en la lista |
| Calendario Principal | Todo en un lugar | Un error afecta tus eventos reales |
| Marcar los eventos con una etiqueta en el título | Simple | Fácil de romper; no aísla nada |

## Consecuencias
- ✅ Limita el impacto de un error (principio de mínimo privilegio).
- ⚠️ El agente igual puede editar y borrar eventos del Principal cuando se le pide (con confirmación).
- 🔁 Si se busca más seguridad: permitir solo lectura sobre el Principal.
