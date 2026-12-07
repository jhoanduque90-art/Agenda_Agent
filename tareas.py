"""Recordatorios sueltos (tareas) en Google Tasks: cosas por hacer que no ocupan un bloque
de tiempo en el calendario, como "llamar mañana a Juan" o "escribirle a la profe".

Limitación de Google: la API de Tasks solo guarda la FECHA de vencimiento, no la hora.
Si el usuario da una hora, se agrega al título y el bot programa un aviso por Telegram
a esa hora exacta (avisos.py).
"""
import json
import re
from datetime import date, datetime, time

import avisos
import gcal
from gcal import ZONA

LISTA = "@default"  # la lista principal "Mis tareas"


def _titulo(titulo: str, hora: str) -> str:
    return f"{titulo.strip()} ({hora.strip()})" if hora.strip() else titulo.strip()


def crear_tarea(titulo: str, fecha: str = "", hora: str = "", notas: str = "") -> str:
    """Crea un recordatorio suelto (tarea) en Google Tasks, para cosas por hacer que no
    necesitan un bloque de tiempo en el calendario: llamar a alguien, escribir algo, comprar algo.

    Args:
        titulo: qué hay que hacer, corto y claro, ej. "Llamar a Juan"
        fecha: día de vencimiento en formato AAAA-MM-DD (opcional; vacío = sin fecha)
        hora: hora del recordatorio en formato HH:MM de 24 horas, ej. "15:30" (opcional). Si se
            da, requiere fecha: el bot enviará un aviso por Telegram a esa hora exacta (Google Tasks
            no guarda la hora, así que también se agrega al título)
        notas: detalles opcionales (número de teléfono, qué decir, etc.)
    """
    try:
        if not titulo.strip():
            return "La tarea necesita un título."
        momento = None
        if hora:
            if not re.fullmatch(r"\d{1,2}:\d{2}", hora.strip()):
                return "Hora inválida: usa el formato HH:MM de 24 horas, ej. 15:30."
            if not fecha:
                return "Para programar un aviso a una hora necesito también la fecha (AAAA-MM-DD)."
            h, m = map(int, hora.strip().split(":"))
            momento = datetime.combine(date.fromisoformat(fecha), time(h, m), ZONA)
            hora = f"{h:02d}:{m:02d}"
        cuerpo = {"title": _titulo(titulo, hora)}
        if fecha:
            date.fromisoformat(fecha)
            cuerpo["due"] = f"{fecha}T00:00:00.000Z"  # Google descarta la hora
        if notas:
            cuerpo["notes"] = notas
        t = gcal.obtener_tasks().tasks().insert(tasklist=LISTA, body=cuerpo).execute()
        cuando = f" para el {fecha}" if fecha else " sin fecha"
        texto = f"Tarea creada en Google Tasks: {t['title']}{cuando}."
        if momento:
            if momento <= datetime.now(ZONA):
                texto += " Esa hora ya pasó, así que no programé el aviso por Telegram."
            else:
                avisos.programar(t["title"], momento, t["id"])
                texto += f" Aviso por Telegram programado para el {momento:%Y-%m-%d} a las {hora}."
        return texto
    except ValueError:
        return "Fecha inválida: usa el formato AAAA-MM-DD."
    except Exception as e:
        return f"Error al crear la tarea: {e}"


def ver_tareas(hasta_fecha: str = "", incluir_completadas: bool = False) -> str:
    """Lista los recordatorios (tareas) de Google Tasks del usuario. Devuelve el id de cada una,
    necesario para completarla o eliminarla.

    Args:
        hasta_fecha: solo tareas que vencen hasta este día, formato AAAA-MM-DD (opcional; vacío = todas)
        incluir_completadas: True para mostrar también las ya completadas
    """
    try:
        params = {"tasklist": LISTA, "showCompleted": incluir_completadas,
                  "showHidden": incluir_completadas, "maxResults": 100}
        if hasta_fecha:
            date.fromisoformat(hasta_fecha)
            params["dueMax"] = f"{hasta_fecha}T23:59:59.000Z"
        items = gcal.obtener_tasks().tasks().list(**params).execute().get("items", [])
        tareas = [{k: v for k, v in {
            "id": t["id"], "titulo": t.get("title", ""), "fecha": (t.get("due") or "")[:10],
            "notas": t.get("notes", ""), "completada": t.get("status") == "completed" or None,
            "aviso_telegram": avisos.hora_de_tarea(t["id"]),
        }.items() if v not in ("", None)} for t in items if t.get("title")]
        tareas.sort(key=lambda t: t.get("fecha", "9999"))
        return json.dumps(tareas, ensure_ascii=False) if tareas else "No hay tareas pendientes."
    except ValueError:
        return "Fecha inválida: usa el formato AAAA-MM-DD."
    except Exception as e:
        return f"Error al leer las tareas: {e}"


def completar_tarea(tarea_id: str) -> str:
    """Marca una tarea de Google Tasks como completada. Obtén primero el id con ver_tareas.

    Args:
        tarea_id: id de la tarea, tal como lo devuelve ver_tareas
    """
    try:
        t = gcal.obtener_tasks().tasks().patch(
            tasklist=LISTA, task=tarea_id, body={"status": "completed"}).execute()
        extra = " (aviso por Telegram cancelado)" if avisos.cancelar_por_tarea(tarea_id) else ""
        return f"Tarea completada: {t.get('title', '')}{extra}"
    except Exception as e:
        return f"Error al completar la tarea: {e}"


def eliminar_tarea(tarea_id: str) -> str:
    """Elimina una tarea de Google Tasks. SOLO usar después de que el usuario confirme cuál borrar.
    Obtén primero el id con ver_tareas.

    Args:
        tarea_id: id de la tarea, tal como lo devuelve ver_tareas
    """
    try:
        servicio = gcal.obtener_tasks().tasks()
        t = servicio.get(tasklist=LISTA, task=tarea_id).execute()
        servicio.delete(tasklist=LISTA, task=tarea_id).execute()
        extra = " (aviso por Telegram cancelado)" if avisos.cancelar_por_tarea(tarea_id) else ""
        return f"Tarea eliminada: {t.get('title', '')}{extra}"
    except Exception as e:
        return f"Error al eliminar la tarea: {e}"
