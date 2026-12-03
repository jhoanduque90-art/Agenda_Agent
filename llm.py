"""Capa de acceso al modelo de lenguaje (LLM), sea cual sea el proveedor.

bot.py solo usa:
    conversacion = nueva_conversacion(instrucciones, herramientas)
    texto = conversacion.enviar("mensaje del usuario")
    texto = transcribir_audio(bytes, "audio/ogg")

El proveedor se elige en .env:
    LLM_PROVEEDOR = gemini (por defecto) | openai | ollama | openrouter | gemini-openai
    LLM_MODELO    = nombre del modelo (si falta, se usa GEMINI_MODEL)
    LLM_API_KEY   = clave del proveedor (no hace falta para gemini ni ollama)
    LLM_BASE_URL  = (opcional) dirección de cualquier otro servicio con formato OpenAI
"""
import inspect
import json
import os
import re

MAX_LLAMADAS = 10  # máximo de rondas modelo -> herramienta por mensaje (igual que Gemini)

# Direcciones de los servicios que aceptan el formato de la API de OpenAI
BASE_URLS = {
    "openai": None,  # None = la dirección oficial de OpenAI
    "ollama": "http://localhost:11434/v1",
    "openrouter": "https://openrouter.ai/api/v1",
    "gemini-openai": "https://generativelanguage.googleapis.com/v1beta/openai/",
}


def proveedor() -> str:
    return os.getenv("LLM_PROVEEDOR", "gemini").strip().lower()


def modelo() -> str:
    return os.getenv("LLM_MODELO") or os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")


def nueva_conversacion(instrucciones: str, herramientas: list):
    p = proveedor()
    if p == "gemini":
        return _ConversacionGemini(instrucciones, herramientas)
    if p in BASE_URLS or os.getenv("LLM_BASE_URL"):
        return _ConversacionOpenAI(instrucciones, herramientas, p)
    raise ValueError(f"LLM_PROVEEDOR desconocido: '{p}'. Usa gemini, {', '.join(BASE_URLS)}.")


# ---------------------------------------------------------------------------
# Gemini nativo: la librería google-genai ejecuta sola el ciclo de herramientas
# ---------------------------------------------------------------------------
_cliente_gemini = None


def _gemini():
    global _cliente_gemini
    if _cliente_gemini is None:
        from google import genai
        _cliente_gemini = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    return _cliente_gemini


class _ConversacionGemini:
    def __init__(self, instrucciones, herramientas):
        from google.genai import types
        self.chat = _gemini().chats.create(
            model=modelo(),
            config=types.GenerateContentConfig(
                system_instruction=instrucciones, tools=list(herramientas),
            ),
        )

    def enviar(self, texto: str) -> str:
        return self.chat.send_message(texto).text or ""


# ---------------------------------------------------------------------------
# Formato OpenAI: el ciclo de herramientas lo escribimos nosotros
# ---------------------------------------------------------------------------
_TIPOS = {str: "string", int: "integer", float: "number", bool: "boolean"}


def esquema_herramienta(funcion) -> dict:
    """Convierte una función de Python en la descripción JSON que lee el modelo.
    Usa la firma (nombres, tipos, valores por defecto) y el docstring (sección Args:)."""
    doc = inspect.getdoc(funcion) or ""
    descripcion, _, seccion_args = doc.partition("Args:")
    textos, actual = {}, None
    for linea in seccion_args.splitlines():
        m = re.match(r"^    (\w+):\s*(.*)$", linea)
        if m:
            actual = m.group(1)
            textos[actual] = m.group(2).strip()
        elif actual and linea.strip():
            textos[actual] += " " + linea.strip()

    propiedades, obligatorios = {}, []
    for nombre, param in inspect.signature(funcion).parameters.items():
        propiedades[nombre] = {"type": _TIPOS.get(param.annotation, "string")}
        if nombre in textos:
            propiedades[nombre]["description"] = textos[nombre]
        if param.default is inspect.Parameter.empty:
            obligatorios.append(nombre)

    return {
        "name": funcion.__name__,
        "description": " ".join(descripcion.split()),
        "parameters": {"type": "object", "properties": propiedades, "required": obligatorios},
    }


class _ConversacionOpenAI:
    def __init__(self, instrucciones, herramientas, prov, cliente=None):
        if cliente is None:
            from openai import OpenAI
            cliente = OpenAI(
                api_key=os.getenv("LLM_API_KEY") or ("ollama" if prov == "ollama" else None),
                base_url=os.getenv("LLM_BASE_URL") or BASE_URLS.get(prov),
            )
        self.cliente = cliente
        self.funciones = {f.__name__: f for f in herramientas}
        self.tools = [{"type": "function", "function": esquema_herramienta(f)} for f in herramientas]
        self.mensajes = [{"role": "system", "content": instrucciones}]

    def _ejecutar(self, nombre: str, argumentos: str) -> str:
        funcion = self.funciones.get(nombre)
        if funcion is None:
            return json.dumps({"error": f"La herramienta '{nombre}' no existe."}, ensure_ascii=False)
        try:
            resultado = funcion(**json.loads(argumentos or "{}"))
        except Exception as e:  # argumentos mal formados o error de la herramienta
            return json.dumps({"error": str(e)}, ensure_ascii=False)
        return resultado if isinstance(resultado, str) else json.dumps(resultado, ensure_ascii=False)

    def enviar(self, texto: str) -> str:
        inicio = len(self.mensajes)
        self.mensajes.append({"role": "user", "content": texto})
        try:
            for _ in range(MAX_LLAMADAS):
                # 1. El modelo razona con todo el historial y las herramientas disponibles
                r = self.cliente.chat.completions.create(
                    model=modelo(), messages=self.mensajes, tools=self.tools,
                )
                msg = r.choices[0].message
                # 2. Si no pide herramientas, esa es la respuesta final
                if not msg.tool_calls:
                    self.mensajes.append({"role": "assistant", "content": msg.content or ""})
                    return msg.content or ""
                # 3. Si pide herramientas: se guarda su pedido, se ejecutan y se le devuelven
                self.mensajes.append({
                    "role": "assistant",
                    "content": msg.content,
                    "tool_calls": [{
                        "id": tc.id, "type": "function",
                        "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                    } for tc in msg.tool_calls],
                })
                for tc in msg.tool_calls:
                    self.mensajes.append({
                        "role": "tool", "tool_call_id": tc.id,
                        "content": self._ejecutar(tc.function.name, tc.function.arguments),
                    })
                # 4. Vuelve al paso 1 con los resultados
            aviso = "Hice demasiadas consultas seguidas sin llegar a una respuesta. ¿Me lo repites más concreto?"
            self.mensajes.append({"role": "assistant", "content": aviso})
            return aviso
        except Exception:
            # Igual que Gemini: si falla, el turno no queda en el historial
            del self.mensajes[inicio:]
            raise


# ---------------------------------------------------------------------------
# Notas de voz: se transcriben con Gemini, sea cual sea el proveedor del chat
# ---------------------------------------------------------------------------
def puede_transcribir() -> bool:
    return bool(os.getenv("GEMINI_API_KEY"))


def transcribir_audio(audio: bytes, mime: str) -> str:
    from google.genai import types
    r = _gemini().models.generate_content(
        model=os.getenv("TRANSCRIPCION_MODELO") or os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        contents=[
            types.Part.from_bytes(data=audio, mime_type=mime),
            "Transcribe este audio en español. Devuelve solo la transcripción, sin comentarios.",
        ],
    )
    return (r.text or "").strip()
