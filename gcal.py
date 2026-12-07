import uuid
from pathlib import Path
from zoneinfo import ZoneInfo

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = [
    "https://www.googleapis.com/auth/calendar",
    # Solo los archivos que crea el propio bot (la hoja de proyectos), no todas tus hojas
    "https://www.googleapis.com/auth/drive.file",
    "https://www.googleapis.com/auth/tasks",  # recordatorios sueltos en Google Tasks
]
ZONA = ZoneInfo("America/Bogota")
NOMBRE_ZONA = "America/Bogota"

# Rutas absolutas: funcionan aunque el bot se inicie desde otra carpeta
CARPETA = Path(__file__).resolve().parent
TOKEN = CARPETA / "token.json"
CREDENCIALES = CARPETA / "credentials.json"


class FaltaAutorizacion(Exception):
    pass


def credenciales(interactivo: bool = False):
    """Devuelve las credenciales de Google. Si faltan o no incluyen todos los permisos:
    - interactivo=True (python gcal.py): abre el navegador para autorizar.
    - interactivo=False (el bot): lanza FaltaAutorizacion en vez de quedarse esperando."""
    creds = None
    if TOKEN.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN))
        if not set(SCOPES) <= set(creds.scopes or []):
            creds = None  # el token es viejo: le faltan permisos (p. ej. Sheets)
    if creds and not creds.valid and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
            TOKEN.write_text(creds.to_json())
        except Exception:
            creds = None  # permiso vencido o revocado
    if not creds or not creds.valid:
        if not interactivo:
            raise FaltaAutorizacion(
                "Falta autorizar Google o el permiso venció. Detén el bot, borra token.json "
                "y ejecuta: python gcal.py"
            )
        flujo = InstalledAppFlow.from_client_secrets_file(str(CREDENCIALES), SCOPES)
        creds = flujo.run_local_server(port=0)
        TOKEN.write_text(creds.to_json())
    return creds


def obtener_servicio():
    return build("calendar", "v3", credentials=credenciales())


def obtener_sheets():
    return build("sheets", "v4", credentials=credenciales())


def obtener_tasks():
    return build("tasks", "v1", credentials=credenciales())


def calendario_plan(servicio, nombre="Plan IA"):
    """Devuelve el ID del calendario 'Plan IA'. Lo crea si no existe."""
    for c in servicio.calendarList().list().execute()["items"]:
        if c["summary"] == nombre:
            return c["id"]
    nuevo = servicio.calendars().insert(
        body={"summary": nombre, "timeZone": NOMBRE_ZONA}
    ).execute()
    return nuevo["id"]


def listar_eventos(servicio, inicio, fin, calendario="primary"):
    res = servicio.events().list(
        calendarId=calendario,
        timeMin=inicio.isoformat(),
        timeMax=fin.isoformat(),
        singleEvents=True,
        orderBy="startTime",
    ).execute()
    return res.get("items", [])


def crear_evento(servicio, titulo, inicio, fin, descripcion="", calendario=None,
                 color_id=None, recordatorio_min=None, asistentes=None, con_meet=False,
                 propiedades=None):
    cal = calendario or calendario_plan(servicio)
    cuerpo = {
        "summary": titulo,
        "description": descripcion,
        "start": {"dateTime": inicio.isoformat(), "timeZone": NOMBRE_ZONA},
        "end": {"dateTime": fin.isoformat(), "timeZone": NOMBRE_ZONA},
    }
    if color_id:
        cuerpo["colorId"] = str(color_id)
    if recordatorio_min is not None:
        cuerpo["reminders"] = {
            "useDefault": False,
            "overrides": [{"method": "popup", "minutes": recordatorio_min}],
        }
    if asistentes:
        cuerpo["attendees"] = [{"email": correo} for correo in asistentes]
    if con_meet:
        cuerpo["conferenceData"] = solicitud_meet()
    if propiedades:
        # Datos ocultos del evento (p. ej. a qué proyecto pertenece un bloque de planificación)
        cuerpo["extendedProperties"] = {"private": propiedades}
    # sendUpdates="all": Google envía la invitación por correo a cada asistente
    # conferenceDataVersion=1: necesario para que Google cree el enlace de Meet
    return servicio.events().insert(
        calendarId=cal, body=cuerpo, sendUpdates="all" if asistentes else "none",
        conferenceDataVersion=1 if con_meet else 0,
    ).execute()


def solicitud_meet():
    """Cuerpo que le pide a Google Calendar crear un enlace de Google Meet para el evento."""
    return {"createRequest": {
        "requestId": uuid.uuid4().hex,  # id único: evita crear dos enlaces si se repite la petición
        "conferenceSolutionKey": {"type": "hangoutsMeet"},
    }}


def enlace_meet(evento):
    """Devuelve el enlace de Meet del evento, o '' si no tiene (o aún se está creando)."""
    if evento.get("hangoutLink"):
        return evento["hangoutLink"]
    for punto in evento.get("conferenceData", {}).get("entryPoints", []):
        if punto.get("entryPointType") == "video":
            return punto.get("uri", "")
    return ""


if __name__ == "__main__":
    # Autoriza (abre el navegador si hace falta) y prepara el calendario y la hoja de proyectos
    credenciales(interactivo=True)
    print("Autorización OK.")
    print("Calendario 'Plan IA':", calendario_plan(obtener_servicio()))
    import planning
    print("Hoja de proyectos:", planning.url_hoja())