# ADR-006 · Capa `llm.py` para cambiar de proveedor de LLM

- **Fecha:** 2026-12-03
- **Estado:** Aceptada · Complementa [ADR-001](ADR-001-gemini-como-llm.md) (Gemini sigue siendo el valor por defecto)

## Contexto
El bot estaba atado a la librería `google-genai`: el chat, las herramientas y la voz dependían de ella.
Se quería poder probar otros modelos (de pago, locales o de otras empresas), comparar cuál respeta
mejor las reglas y entender cómo funciona por dentro el ciclo de herramientas.

## Decisión
Crear `llm.py`, el único archivo que habla con el modelo. `bot.py` solo usa
`nueva_conversacion()` y `conversacion.enviar(texto)`. El proveedor se elige en `.env`:

- `gemini` (por defecto): librería nativa de Google, que ejecuta sola el ciclo de herramientas.
- Formato **OpenAI** (`openai`, `ollama`, `openrouter`, `gemini-openai` o cualquier `LLM_BASE_URL`):
  el ciclo de herramientas está escrito a mano en `llm.py`, y los esquemas JSON de las herramientas
  se generan desde la firma y el docstring de cada función.

Las notas de voz siguen transcribiéndose con Gemini sea cual sea el proveedor del chat.

## Alternativas consideradas
| Opción | A favor | En contra |
|--------|---------|-----------|
| Capa propia con formato OpenAI (elegida) | Un solo código sirve para muchos proveedores; se aprende el ciclo agéntico | Código propio que mantener |
| Reemplazar Gemini por un proveedor fijo | Simple | Vuelve a quedar atado a uno |
| LiteLLM / PydanticAI / LangChain | Menos código, más proveedores | Esconden el ciclo que se quería entender; dependencia grande |
| SDK propio de cada proveedor (p. ej. Anthropic) | Aprovecha funciones exclusivas | Un adaptador por proveedor |

## Consecuencias
- ✅ Cambiar de modelo o proveedor es editar `.env`; `herramientas.py` y `gcal.py` no cambian.
- ✅ Los [casos de prueba](../evals/casos_de_prueba.md) permiten comparar modelos.
- ⚠️ Los modelos pequeños (sobre todo locales) usan peor las herramientas.
- ⚠️ Las notas de voz necesitan `GEMINI_API_KEY` aunque el chat use otro proveedor.
- ⚠️ El esquema JSON solo entiende tipos simples (`str`, `int`, `float`, `bool`) y docstrings con sección `Args:`.
- 🔁 Para un proveedor sin formato OpenAI, agregar otra clase en `llm.py` con el mismo método `enviar()`.
- 🔁 Transcripción configurable (p. ej. Whisper local) si se quiere dejar de depender de Gemini.
