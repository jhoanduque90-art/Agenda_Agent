# ADR-001 · Gemini como LLM y para transcribir la voz

- **Fecha:** 2026-12-01
- **Estado:** Aceptada · Complementada por [ADR-006](ADR-006-capa-llm-multiproveedor.md): Gemini es el proveedor por defecto, pero se puede cambiar

## Contexto
El agente necesita un LLM que entienda español, use herramientas (*function calling*) y procese
notas de voz. Al ser un proyecto personal y de aprendizaje, el costo debía ser cero o muy bajo.

## Decisión
Usar **Gemini** mediante el SDK `google-genai`, con el modelo configurable en `GEMINI_MODEL`
(por defecto `gemini-3.5-flash-lite`). El mismo modelo transcribe los audios.

## Alternativas consideradas
| Opción | A favor | En contra |
|--------|---------|-----------|
| Gemini (elegida) | Plan gratuito, multimodal (audio), *function calling* automático en el SDK | Cuotas del plan gratuito; los modelos *lite* siguen peor las reglas complejas |
| Otro LLM comercial por API | Algunos siguen mejor las instrucciones | Costo por uso; la voz requiere otro servicio |
| Modelo local (Ollama) | Gratis y privado | Necesita buen hardware; *tool use* menos confiable |
| Whisper aparte para la voz | Transcripción muy precisa | Una pieza más que instalar y mantener |

## Consecuencias
- ✅ Una sola clave y un solo proveedor para texto y voz.
- ✅ Cambiar de modelo es editar `.env`.
- ⚠️ Los mensajes y audios se envían a la API de Google.
- 🔁 Si el modelo *lite* se salta reglas, probar uno más capaz y comparar con los [casos de prueba](../evals/casos_de_prueba.md).
