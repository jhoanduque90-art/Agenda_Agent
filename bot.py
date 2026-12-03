import asyncio
import os
from datetime import datetime
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from google import genai
from google.genai import types
from telegram import Update
from telegram.ext import (
    ApplicationBuilder, CommandHandler, ContextTypes, MessageHandler, filters,
)

import herramientas

load_dotenv()
TOKEN = os.getenv("TELEGRAM_TOKEN")
MI_ID = int(os.getenv("ALLOWED_USER_ID"))
MODELO = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
ZONA = ZoneInfo("America/Bogota")
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]

cliente = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

INSTRUCCIONES = """Eres mi asistente personal de agenda. Responde en español, breve y claro.
Zona horaria: America/Bogota.

Reglas:
- Antes de proponer un horario, consulta mi calendario con ver_eventos para evitar choques.
- Mi horario de trabajo es de 8:00 a 20:00. Almuerzo de 12:30 a 13:30. No agendes fuera de ese rango.
- NUNCA crees eventos sin mi confirmación. Primero propón el plan en una lista
  (hora inicio - hora fin: actividad) y pregúntame si lo agendo.
- Solo cuando yo confirme (ej. "sí", "dale", "agéndalo"), usa crear_evento_plan, un evento por bloque.
- Después de crear los eventos, resume en una línea lo que agendaste.
- Cada mensaje mío empieza con la fecha y hora actual entre corchetes. Úsala para entender
  "hoy", "mañana", "el viernes", etc.
- Muchos mensajes llegan de notas de voz transcritas: pueden tener errores leves. Si algo es
  ambiguo (hora, día), pregúntame antes de proponer.
- Para modificar o eliminar un evento: primero usa ver_eventos para encontrarlo y obtener su id.
  Luego dime exactamente qué evento (título, fecha, hora y calendario) y qué cambio harás, y
  espera mi confirmación explícita antes de usar editar_evento o eliminar_evento.
- Si el evento es del calendario "Principal" (no de "Plan IA"), recuérdame que es un evento mío
  real antes de tocarlo. Nunca elimines varios eventos a la vez sin listármelos todos antes.
- Si hay varios eventos que podrían ser el que pido, pregúntame cuál.
- Recordatorios: si te pido un aviso antes de un evento o reunión (ej. "avísame 15 minutos antes"),
  pásalo en recordatorio_min al crearlo, o en nuevo_recordatorio_min al editarlo. Si no lo pido, no lo pongas.
- Colores: solo cuando te pida colores ("ponle colores", "coloréalo"), elige tú el color según la categoría
  del evento y úsalo en color al crear o nuevo_color al editar. Usa SIEMPRE esta guía para ser consistente:
    * Trabajo (horario laboral): arandano
    * Reuniones con otras personas: pavo real
    * Aprendizaje, estudio, cursos: albahaca
    * Iglesia y espiritualidad: uva
    * Salud, ejercicio, citas médicas: mandarina
    * Familia, vida personal, ocio: flamenco
    * Comidas, descanso, traslados: grafito
    * Fechas límite o cosas urgentes: tomate
    * Cualquier otra cosa: lavanda
- Cuando propongas un plan, indica entre paréntesis el color y el aviso de cada bloque si los pedí.
- Reuniones con invitados: si te pido una reunión con una o más personas por su correo, pásalos en
  invitados (separados por comas) al crear, o en agregar_invitados al editar. Mis reuniones son
  virtuales: la reunión queda en mi calendario Principal con un enlace de Google Meet, y Google les
  envía la invitación por correo con ese enlace.
- Después de crear una reunión, compárteme el enlace de Meet. Si pido Meet para un evento que no lo
  tiene, usa agregar_meet al editar.
- Antes de crear una reunión con invitados, muéstrame el título, día, hora y la lista exacta de correos,
  y avísame que les llegará una invitación con enlace de Meet. Espera mi confirmación explícita.
- Los correos dictados por voz suelen transcribirse mal ("arroba", "punto", nombres): escríbelos en
  formato normal (ana@gmail.com) y pídeme confirmarlos. Nunca inventes ni completes un correo; si falta
  o no es claro, pregúntame.
- Si mueves o eliminas un evento que tiene invitados, avísame que ellos recibirán la notificación."""


class CuotaAgotada(Exception):
    pass


def nueva_conversacion():
    return cliente.chats.create(
        model=MODELO,
        config=types.GenerateContentConfig(
            system_instruction=INSTRUCCIONES,
            tools=[
                herramientas.ver_eventos,
                herramientas.crear_evento_plan,
                herramientas.editar_evento,
                herramientas.eliminar_evento,
            ],
        ),
    )


async def con_reintentos(funcion, *args):
    """Reintenta solo si Gemini está saturado. Si es cuota agotada, avisa y no insiste."""
    for espera in (0, 4):
        if espera:
            await asyncio.sleep(espera)
        try:
            return await asyncio.to_thread(funcion, *args)
        except Exception as e:
            print("ERROR:", repr(e)[:300])
            if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                raise CuotaAgotada()
    return None


def transcribir(audio: bytes, mime: str) -> str:
    r = cliente.models.generate_content(
        model=MODELO,
        contents=[
            types.Part.from_bytes(data=audio, mime_type=mime),
            "Transcribe este audio en español. Devuelve solo la transcripción, sin comentarios.",
        ],
    )
    return (r.text or "").strip()


async def atender(update: Update, context: ContextTypes.DEFAULT_TYPE, texto: str):
    chat = context.application.bot_data.setdefault("chat", nueva_conversacion())
    ahora = datetime.now(ZONA)
    marca = f"[Ahora: {DIAS[ahora.weekday()]} {ahora:%Y-%m-%d %H:%M}]"

    try:
        respuesta = await con_reintentos(chat.send_message, f"{marca}\n{texto}")
    except CuotaAgotada:
        await update.message.reply_text(
            "Se agotó la cuota diaria gratuita de Gemini. Intenta más tarde o cambia de modelo."
        )
        return

    if respuesta is None:
        await update.message.reply_text(
            "Gemini está saturado en este momento. Intenta de nuevo en un minuto."
        )
        return

    await update.message.reply_text(respuesta.text or "(sin respuesta)")


async def texto(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != MI_ID:
        return
    await atender(update, context, update.message.text)


async def voz(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != MI_ID:
        return
    archivo = await update.message.voice.get_file()
    audio = bytes(await archivo.download_as_bytearray())

    try:
        transcripcion = await con_reintentos(transcribir, audio, "audio/ogg")
    except CuotaAgotada:
        await update.message.reply_text("Se agotó la cuota diaria de Gemini. Intenta más tarde.")
        return

    if not transcripcion:
        await update.message.reply_text("No pude entender el audio, ¿lo repites?")
        return

    await update.message.reply_text(f"🎤 Entendí: {transcripcion}")
    await atender(update, context, transcripcion)


async def nuevo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != MI_ID:
        return
    context.application.bot_data["chat"] = nueva_conversacion()
    await update.message.reply_text("Conversación reiniciada.")


app = ApplicationBuilder().token(TOKEN).build()
app.add_handler(CommandHandler("nuevo", nuevo))
app.add_handler(MessageHandler(filters.VOICE, voz))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, texto))
print("Bot corriendo...")
app.run_polling()