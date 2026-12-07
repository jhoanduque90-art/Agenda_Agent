"""Avisos a la hora exacta por Telegram, como complemento de Google Tasks
(su API no guarda la hora: ver ADR-008 y ADR-009).

- Los avisos se guardan en avisos.json (local, fuera de git) para no perderse al reiniciar.
- bot.py ejecuta revisar_periodicamente() en segundo plano: cada 30 s envía los avisos vencidos.
- Si el bot estaba apagado a la hora del aviso, lo envía al encender, marcado como atrasado.
"""
import asyncio
import json
import uuid
from datetime import datetime

import gcal
from gcal import ZONA

ARCHIVO = gcal.CARPETA / "avisos.json"
INTERVALO_S = 30


def _cargar():
    if not ARCHIVO.exists():
        return []
    try:
        return json.loads(ARCHIVO.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []


def _guardar(avisos):
    tmp = ARCHIVO.with_suffix(".tmp")
    tmp.write_text(json.dumps(avisos, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(ARCHIVO)  # escritura atómica: no deja el archivo a medias


def programar(texto: str, cuando: datetime, tarea_id: str = "") -> str:
    avisos = _cargar()
    aviso = {"id": uuid.uuid4().hex[:8], "texto": texto, "cuando": cuando.isoformat(),
             "tarea_id": tarea_id, "enviado": False}
    avisos.append(aviso)
    _guardar(avisos)
    return aviso["id"]


def pendientes():
    return [a for a in _cargar() if not a["enviado"]]


def hora_de_tarea(tarea_id: str) -> str:
    for a in pendientes():
        if a["tarea_id"] == tarea_id:
            return datetime.fromisoformat(a["cuando"]).strftime("%Y-%m-%d %H:%M")
    return ""


def cancelar_por_tarea(tarea_id: str) -> int:
    avisos = _cargar()
    quedan = [a for a in avisos if a["enviado"] or a["tarea_id"] != tarea_id]
    _guardar(quedan)
    return len(avisos) - len(quedan)


def _tarea_completada(tarea_id: str) -> bool:
    if not tarea_id:
        return False
    try:
        t = gcal.obtener_tasks().tasks().get(tasklist="@default", task=tarea_id).execute()
        return t.get("status") == "completed" or t.get("deleted", False)
    except Exception:
        return False  # si no se puede consultar, mejor avisar


async def revisar(enviar_mensaje):
    """Envía los avisos vencidos. enviar_mensaje(texto) es una corrutina que manda el mensaje."""
    ahora = datetime.now(ZONA)
    avisos = _cargar()
    cambio = False
    for a in avisos:
        if a["enviado"]:
            continue
        cuando = datetime.fromisoformat(a["cuando"])
        if cuando > ahora:
            continue
        if not await asyncio.to_thread(_tarea_completada, a["tarea_id"]):
            atraso = (ahora - cuando).total_seconds() / 60
            nota = f" (atrasado: era para las {cuando:%H:%M} del {cuando:%d/%m})" if atraso > 5 else ""
            try:
                await enviar_mensaje(f"⏰ Recordatorio: {a['texto']}{nota}")
            except Exception as e:
                print(f"No se pudo enviar el aviso {a['id']}: {e!r}")
                continue  # se reintenta en la siguiente revisión
        a["enviado"] = True
        cambio = True
    if cambio:
        # se conservan solo los avisos de los últimos días para que el archivo no crezca
        _guardar([a for a in avisos if not a["enviado"]
                  or (ahora - datetime.fromisoformat(a["cuando"])).days < 7])


async def revisar_periodicamente(enviar_mensaje):
    while True:
        try:
            await revisar(enviar_mensaje)
        except Exception as e:
            print(f"Error revisando avisos: {e!r}")
        await asyncio.sleep(INTERVALO_S)
