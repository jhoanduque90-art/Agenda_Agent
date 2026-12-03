import os
import uuid
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/calendar"]
ZONA = ZoneInfo("America/Bogota")
NOMBRE_ZONA = "America/Bogota"


def obtener_servicio():
    creds = None
    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flujo = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
            creds = flujo.run_local_server(port=0)
        with open("token.json", "w") as f:
            f.write(creds.to_json())
    return build("calendar", "v3", credentials=creds)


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
                 color_id=None, recordatorio_min=None, asistentes=None, con_meet=False):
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
    servicio = obtener_servicio()

    manana = datetime.now(ZONA).replace(hour=9, minute=0, second=0, microsecond=0) + timedelta(days=1)
    evento = crear_evento(
        servicio,
        "Prueba Agenda Bot",
        manana,
        manana + timedelta(minutes=30),
        "Evento de prueba creado por mi agente",
    )
    print("Evento creado:", evento["summary"], "|", evento["start"]["dateTime"])