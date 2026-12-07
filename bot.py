import asyncio
import os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from telegram import Update
from telegram.error import NetworkError, RetryAfter, TimedOut
from telegram.ext import (
    ApplicationBuilder, CommandHandler, ContextTypes, MessageHandler, filters,
)

import herramientas
import llm
import avisos
import planning
import tareas

load_dotenv()
TOKEN = os.getenv("TELEGRAM_TOKEN")
MI_ID = int(os.getenv("ALLOWED_USER_ID"))
ZONA = ZoneInfo("America/Bogota")
# Minutos sin mensajes tras los cuales se empieza una conversación nueva (0 = nunca)
INACTIVIDAD_MIN = int(os.getenv("INACTIVIDAD_MIN", "30"))
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]

INSTRUCCIONES = """Eres mi asistente personal de agenda. Responde en español, breve y claro.
Escribe en texto plano: sin asteriscos, sin negritas ni otro formato Markdown (Telegram los muestra tal cual).
Zona horaria: America/Bogota.

Reglas:
- Antes de proponer un horario, consulta mi calendario con ver_eventos para evitar choques.
- Mi horario habitual es de 8:00 a 20:00, con almuerzo de 12:30 a 13:30. Úsalo cuando te pida buscar o
  proponer un horario. Si yo te doy una hora concreta, respétala aunque esté fuera de ese rango: puedes
  mencionarlo en una frase, pero propónla y pide confirmación como siempre; no te niegues.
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
- Cuando muestres una reunión que tenga enlace de Meet (al crearla o al consultar la agenda),
  escribe el enlace completo, no solo que está disponible.
- Después de crear una reunión, compárteme el enlace de Meet. Si pido Meet para un evento que no lo
  tiene, usa agregar_meet al editar.
- Antes de crear una reunión con invitados, muéstrame el título, día, hora y la lista exacta de correos,
  y avísame que les llegará una invitación con enlace de Meet. Espera mi confirmación explícita.
- Los correos dictados por voz suelen transcribirse mal ("arroba", "punto", nombres): escríbelos en
  formato normal (ana@gmail.com) y pídeme confirmarlos. Nunca inventes ni completes un correo; si falta
  o no es claro, pregúntame.
- Si mueves o eliminas un evento que tiene invitados, avísame que ellos recibirán la notificación.

Planificación semanal por proyectos:
- Mis proyectos están en una hoja de Google Sheets. Usa ver_proyectos para leerlos y guardar_proyecto
  para crear o actualizar uno; antes de guardar, repíteme los datos y espera mi confirmación.
- Cuando te pida planear la semana: 1) ver_proyectos y horas_libres; 2) recomiéndame horas por proyecto
  partiendo de sugerencia_horas_semana (calculada por el código), ajustando por prioridad, fecha límite
  y horas libres reales, y explícame en una línea el porqué de cada una; 3) cuando esté de acuerdo con las
  horas, usa proponer_plan_semanal y muéstrame los bloques agrupados por día; 4) solo cuando confirme el
  plan, usa agendar_plan con su plan_id. No uses crear_evento_plan para los bloques de un plan.
- Si piden más horas de las libres, o quedan horas_sin_ubicar, dímelo y propón qué recortar.
- Si una fecha límite está vencida o un proyecto no tiene datos clave (horas restantes o fecha límite),
  menciónalo y pregúntame si lo actualizo.
- Para revisar cómo voy, usa avance_proyectos y compáralo con lo planeado.
- Si no indico la semana, planea desde el próximo lunes (o desde hoy si te lo pido).

Recordatorios sueltos (Google Tasks):
- Si te pido recordar algo que no necesita un bloque de tiempo (llamar a alguien, escribir, comprar,
  enviar algo; frases como "recuérdame", "tengo que", "no olvides"), usa crear_tarea, NO un evento.
- Si pido un espacio para trabajar en algo o una reunión, eso sí es un evento del calendario.
  Si no es claro cuál de los dos quiero, pregúntame.
- Como crear una tarea no afecta mi calendario, si la petición es clara créala directamente y
  dime en una línea qué creaste y para qué día. Si falta el día y lo necesita, pregúntame.
- Si doy una hora, pásala en hora (HH:MM, 24 h): el bot me enviará un aviso por Telegram a esa hora.
  Dímelo al confirmar ("te aviso por aquí a las 15:30"). Si doy hora pero no día, asume hoy si la hora
  aún no pasó; si ya pasó, pregúntame.
- Para "qué tengo pendiente" usa ver_tareas (y ver_eventos si pregunto por la agenda completa).
- Para marcar hecha una tarea usa completar_tarea. Para borrarla, confírmame cuál antes de eliminar_tarea."""


MAX_TELEGRAM = 4000  # Telegram admite hasta 4096 caracteres por mensaje


def _partes(texto: str):
    """Divide un texto largo en partes que quepan en un mensaje de Telegram (corta en saltos de línea)."""
    partes = []
    while len(texto) > MAX_TELEGRAM:
        corte = texto.rfind("\n", 0, MAX_TELEGRAM)
        corte = corte if corte > 0 else MAX_TELEGRAM
        partes.append(texto[:corte])
        texto = texto[corte:].lstrip("\n")
    return partes + [texto]


async def enviar(update: Update, texto: str):
    """Envía un mensaje sin perderlo: si Telegram pide esperar (límite de mensajes), espera y
    reintenta; si hay un error de red pasajero, reintenta una vez."""
    for parte in _partes(texto or "(sin respuesta)"):
        for intento in range(3):
            try:
                await update.effective_message.reply_text(parte)
                break
            except RetryAfter as e:
                espera = e.retry_after.total_seconds() if hasattr(e.retry_after, "total_seconds") else e.retry_after
                print(f"Telegram pidió esperar {espera:.0f} s (límite de mensajes). Reintentando...")
                await asyncio.sleep(espera + 1)
            except (TimedOut, NetworkError) as e:
                if intento == 2:
                    raise
                print(f"Error de red con Telegram ({e}). Reintentando...")
                await asyncio.sleep(2)


async def manejar_error(update: object, context: ContextTypes.DEFAULT_TYPE):
    """Registra los errores en una línea. Los errores de red pasajeros solo se anotan."""
    error = context.error
    if isinstance(error, (NetworkError, TimedOut)):
        print(f"Aviso de red con Telegram (se reintenta solo): {error}")
        return
    print(f"ERROR: {error!r}")


class CuotaAgotada(Exception):
    pass


HERRAMIENTAS = [
    herramientas.ver_eventos,
    herramientas.crear_evento_plan,
    herramientas.editar_evento,
    herramientas.eliminar_evento,
    planning.ver_proyectos,
    planning.guardar_proyecto,
    planning.horas_libres,
    planning.proponer_plan_semanal,
    planning.agendar_plan,
    planning.avance_proyectos,
    tareas.crear_tarea,
    tareas.ver_tareas,
    tareas.completar_tarea,
    tareas.eliminar_tarea,
]


def nueva_conversacion():
    return llm.nueva_conversacion(INSTRUCCIONES, HERRAMIENTAS)


async def con_reintentos(funcion, *args):
    """Reintenta una vez si el modelo falla. Si es cuota agotada (429), avisa y no insiste."""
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


def conversacion_actual(context: ContextTypes.DEFAULT_TYPE, ahora: datetime):
    """Devuelve la conversación en curso. Si pasaron más de INACTIVIDAD_MIN minutos desde el
    último mensaje, empieza una nueva: el historial no crece sin límite y cada mensaje sale
    más barato. Devuelve (conversacion, se_reinicio)."""
    datos = context.application.bot_data
    ultimo = datos.get("ultimo_mensaje")
    vencida = (
        INACTIVIDAD_MIN > 0 and ultimo is not None
        and ahora - ultimo > timedelta(minutes=INACTIVIDAD_MIN)
    )
    se_reinicio = False
    if "chat" not in datos or vencida:
        se_reinicio = "chat" in datos
        datos["chat"] = nueva_conversacion()
    datos["ultimo_mensaje"] = ahora
    return datos["chat"], se_reinicio


async def atender(update: Update, context: ContextTypes.DEFAULT_TYPE, texto: str):
    ahora = datetime.now(ZONA)
    chat, se_reinicio = conversacion_actual(context, ahora)
    if se_reinicio:
        await enviar(update, 
            f"🔄 Pasaron más de {INACTIVIDAD_MIN} min sin hablar: empecé una conversación nueva. "
            "Si me respondías a una propuesta anterior, repíteme qué quieres agendar."
        )
    marca = f"[Ahora: {DIAS[ahora.weekday()]} {ahora:%Y-%m-%d %H:%M}]"

    try:
        respuesta = await con_reintentos(chat.enviar, f"{marca}\n{texto}")
    except CuotaAgotada:
        await enviar(update, 
            "Se agotó la cuota del modelo de IA. Intenta más tarde o cambia de modelo."
        )
        return

    if respuesta is None:
        await enviar(update, 
            "El modelo de IA no respondió (saturado o con error). Intenta de nuevo en un minuto."
        )
        return

    await enviar(update, respuesta)


async def texto(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != MI_ID:
        return
    if update.message is None:  # mensaje editado: se ignora
        return
    await atender(update, context, update.message.text)


async def voz(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != MI_ID:
        return
    if not llm.puede_transcribir():
        await enviar(update, "Las notas de voz necesitan GEMINI_API_KEY en el .env.")
        return
    archivo = await update.message.voice.get_file()
    audio = bytes(await archivo.download_as_bytearray())

    try:
        transcripcion = await con_reintentos(llm.transcribir_audio, audio, "audio/ogg")
    except CuotaAgotada:
        await enviar(update, "Se agotó la cuota de Gemini para transcribir. Intenta más tarde.")
        return

    if not transcripcion:
        await enviar(update, "No pude entender el audio, ¿lo repites?")
        return

    await enviar(update, f"🎤 Entendí: {transcripcion}")
    await atender(update, context, transcripcion)


async def nuevo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != MI_ID:
        return
    context.application.bot_data["chat"] = nueva_conversacion()
    await enviar(update, "Conversación reiniciada.")


async def iniciar_avisos(application):
    """Arranca en segundo plano la revisión de avisos de recordatorios (cada 30 s)."""
    async def enviar_aviso(texto):
        await application.bot.send_message(chat_id=MI_ID, text=texto)
    application.bot_data["tarea_avisos"] = asyncio.create_task(avisos.revisar_periodicamente(enviar_aviso))


async def detener_avisos(application):
    tarea = application.bot_data.get("tarea_avisos")
    if tarea:
        tarea.cancel()


app = ApplicationBuilder().token(TOKEN).post_init(iniciar_avisos).post_shutdown(detener_avisos).build()
app.add_handler(CommandHandler("nuevo", nuevo))
app.add_handler(MessageHandler(filters.VOICE, voz))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, texto))
app.add_error_handler(manejar_error)
print(f"Bot corriendo... (proveedor: {llm.proveedor()}, modelo: {llm.modelo()})")
app.run_polling()