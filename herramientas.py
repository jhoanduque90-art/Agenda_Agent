import json
import unicodedata
from datetime import datetime

from gcal import (
    NOMBRE_ZONA, ZONA, calendario_plan, crear_evento, listar_eventos, obtener_servicio,
)

# Colores de Google Calendar (nombre -> colorId)
COLORES = {
    "lavanda": "1", "salvia": "2", "uva": "3", "flamenco": "4", "banana": "5",
    "mandarina": "6", "pavo real": "7", "grafito": "8", "arandano": "9",
    "albahaca": "10", "tomate": "11",
}


def _color_id(nombre: str):
    """Devuelve el colorId para un nombre de color, o None si no existe o viene vacío."""
    limpio = unicodedata.normalize("NFD", nombre.strip().lower())
    limpio = "".join(c for c in limpio if unicodedata.category(c) != "Mn")
    return COLORES.get(limpio)


def _parsear(texto: str) -> datetime:
    dt = datetime.fromisoformat(texto)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=ZONA)
    return dt


def _id_calendario(servicio, nombre: str) -> str:
    return "primary" if nombre.strip().lower().startswith("princ") else calendario_plan(servicio)


def ver_eventos(fecha_inicio: str, fecha_fin: str) -> str:
    """Consulta los eventos del calendario del usuario en un rango de tiempo.
    Revisa el calendario principal y el calendario 'Plan IA'. Devuelve el id de cada evento,
    necesario para editarlo o eliminarlo.

    Args:
        fecha_inicio: inicio del rango en formato ISO 8601, ej. 2026-12-01T00:00:00
        fecha_fin: fin del rango en formato ISO 8601, ej. 2026-12-01T23:59:59
    """
    servicio = obtener_servicio()
    ini, fin = _parsear(fecha_inicio), _parsear(fecha_fin)
    calendarios = [("Principal", "primary"), ("Plan IA", calendario_plan(servicio))]
    resultado = []
    for nombre, cal_id in calendarios:
        for e in listar_eventos(servicio, ini, fin, cal_id):
            resultado.append({
                "id": e["id"],
                "calendario": nombre,
                "titulo": e.get("summary", "(sin título)"),
                "inicio": e["start"].get("dateTime", e["start"].get("date")),
                "fin": e["end"].get("dateTime", e["end"].get("date")),
            })
    resultado.sort(key=lambda x: x["inicio"])
    return json.dumps(resultado, ensure_ascii=False)


def crear_evento_plan(
    titulo: str,
    inicio: str,
    fin: str,
    descripcion: str = "",
    color: str = "",
    recordatorio_min: int = -1,
) -> str:
    """Crea un evento en el calendario 'Plan IA' del usuario.
    SOLO usar después de que el usuario haya confirmado explícitamente el plan.

    Args:
        titulo: título del evento
        inicio: inicio en formato ISO 8601, ej. 2026-12-01T09:00:00
        fin: fin en formato ISO 8601, ej. 2026-12-01T10:30:00
        descripcion: detalles opcionales
        color: nombre del color (opcional). Valores válidos: lavanda, salvia, uva, flamenco,
            banana, mandarina, pavo real, grafito, arandano, albahaca, tomate. Vacío = sin color.
        recordatorio_min: minutos antes del evento para la notificación (ej. 5 o 15).
            -1 = usar el recordatorio predeterminado del calendario.
    """
    try:
        servicio = obtener_servicio()
        color_id = _color_id(color) if color else None
        if color and not color_id:
            return f"Color desconocido: '{color}'. Usa uno de: {', '.join(COLORES)}."
        evento = crear_evento(
            servicio, titulo, _parsear(inicio), _parsear(fin), descripcion,
            color_id=color_id,
            recordatorio_min=recordatorio_min if recordatorio_min >= 0 else None,
        )
        extra = ""
        if color_id:
            extra += f", color {color}"
        if recordatorio_min >= 0:
            extra += f", aviso {recordatorio_min} min antes"
        return f"Evento creado: {evento['summary']} ({evento['start']['dateTime']}{extra})"
    except Exception as e:
        return f"Error al crear el evento: {e}"


def editar_evento(
    evento_id: str,
    calendario: str,
    nuevo_titulo: str = "",
    nuevo_inicio: str = "",
    nuevo_fin: str = "",
    nueva_descripcion: str = "",
    nuevo_color: str = "",
    nuevo_recordatorio_min: int = -1,
) -> str:
    """Modifica un evento existente (título, horario, descripción, color o recordatorio).
    SOLO usar después de que el usuario haya confirmado explícitamente el cambio exacto.
    Obtén primero el evento_id con ver_eventos. Deja vacío lo que no se deba cambiar.
    Si se da nuevo_inicio sin nuevo_fin, se conserva la duración original.

    Args:
        evento_id: id del evento, tal como lo devuelve ver_eventos
        calendario: 'Principal' o 'Plan IA', tal como lo devuelve ver_eventos
        nuevo_titulo: nuevo título (opcional)
        nuevo_inicio: nuevo inicio en ISO 8601, ej. 2026-12-01T10:00:00 (opcional)
        nuevo_fin: nuevo fin en ISO 8601 (opcional)
        nueva_descripcion: nueva descripción (opcional)
        nuevo_color: nombre del color (opcional). Valores válidos: lavanda, salvia, uva, flamenco,
            banana, mandarina, pavo real, grafito, arandano, albahaca, tomate.
        nuevo_recordatorio_min: minutos antes del evento para la notificación (ej. 5 o 15).
            -1 = no cambiar el recordatorio.
    """
    try:
        servicio = obtener_servicio()
        cal = _id_calendario(servicio, calendario)
        evento = servicio.events().get(calendarId=cal, eventId=evento_id).execute()

        cambios = {}
        if nuevo_titulo:
            cambios["summary"] = nuevo_titulo
        if nueva_descripcion:
            cambios["description"] = nueva_descripcion

        if nuevo_color:
            color_id = _color_id(nuevo_color)
            if not color_id:
                return f"Color desconocido: '{nuevo_color}'. Usa uno de: {', '.join(COLORES)}."
            cambios["colorId"] = color_id

        if nuevo_recordatorio_min >= 0:
            cambios["reminders"] = {
                "useDefault": False,
                "overrides": [{"method": "popup", "minutes": nuevo_recordatorio_min}],
            }

        if nuevo_inicio:
            ini = _parsear(nuevo_inicio)
            if nuevo_fin:
                fin = _parsear(nuevo_fin)
            else:
                if "dateTime" not in evento["start"]:
                    return "Es un evento de todo el día; indica también nuevo_fin."
                viejo_ini = datetime.fromisoformat(evento["start"]["dateTime"])
                viejo_fin = datetime.fromisoformat(evento["end"]["dateTime"])
                fin = ini + (viejo_fin - viejo_ini)
            cambios["start"] = {"dateTime": ini.isoformat(), "timeZone": NOMBRE_ZONA}
            cambios["end"] = {"dateTime": fin.isoformat(), "timeZone": NOMBRE_ZONA}
        elif nuevo_fin:
            cambios["end"] = {"dateTime": _parsear(nuevo_fin).isoformat(), "timeZone": NOMBRE_ZONA}

        if not cambios:
            return "No se indicó ningún cambio."

        nuevo = servicio.events().patch(calendarId=cal, eventId=evento_id, body=cambios).execute()
        return f"Evento actualizado: {nuevo.get('summary', '(sin título)')} ({nuevo['start'].get('dateTime', nuevo['start'].get('date'))})"
    except Exception as e:
        return f"Error al editar el evento: {e}"


def eliminar_evento(evento_id: str, calendario: str) -> str:
    """Elimina un evento del calendario.
    SOLO usar después de que el usuario haya confirmado explícitamente cuál evento borrar.
    Obtén primero el evento_id con ver_eventos.

    Args:
        evento_id: id del evento, tal como lo devuelve ver_eventos
        calendario: 'Principal' o 'Plan IA', tal como lo devuelve ver_eventos
    """
    try:
        servicio = obtener_servicio()
        cal = _id_calendario(servicio, calendario)
        evento = servicio.events().get(calendarId=cal, eventId=evento_id).execute()
        servicio.events().delete(calendarId=cal, eventId=evento_id).execute()
        return f"Evento eliminado: {evento.get('summary', '(sin título)')}"
    except Exception as e:
        return f"Error al eliminar el evento: {e}"