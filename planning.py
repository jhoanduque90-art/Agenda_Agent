"""Planificación semanal por proyectos.

Reparto de trabajo:
- Google Sheets guarda los proyectos (los puedes editar a mano o hablándole al agente).
- El CÓDIGO calcula: horas sugeridas, huecos libres y ubicación de los bloques sin choques.
- El LLM conversa: recomienda, explica, ajusta contigo y solo agenda cuando confirmas.
"""
import json
import os
import uuid
from datetime import date, datetime, time, timedelta

import gcal
from gcal import NOMBRE_ZONA, ZONA

HOJA = "Proyectos"
TITULO = "Agenda Bot - Proyectos"
COLUMNAS = ["Proyecto", "Prioridad", "Fecha límite", "Horas restantes", "Máx horas/semana",
            "Preferencia", "Bloque (min)", "Color", "Activo", "Notas"]
ARCHIVO_ID = gcal.CARPETA / "proyectos_sheet_id.txt"
PRIORIDADES = {"alta": 0, "media": 1, "baja": 2}
HORAS_POR_PRIORIDAD = {"alta": 6, "media": 4, "baja": 2}  # si no hay fecha límite ni máximo
PREFERENCIAS = {"mañana", "tarde", "cualquiera"}
MIN_BLOQUE = 30

_PLANES = {}  # planes propuestos en esta sesión: id -> {"bloques": [...], "agendado": bool}


# ---------------------------------------------------------------------------
# Configuración del horario (en .env, con valores por defecto)
# ---------------------------------------------------------------------------
def _hora(texto):
    h, m = texto.strip().split(":")
    return time(int(h), int(m))


def _config():
    almuerzo = os.getenv("PLAN_ALMUERZO", "12:30-13:30").split("-")
    return {
        "dias": {int(d) for d in os.getenv("PLAN_DIAS", "0,1,2,3,4,5").split(",") if d.strip()},
        "inicio": _hora(os.getenv("PLAN_INICIO", "08:00")),
        "fin": _hora(os.getenv("PLAN_FIN", "20:00")),
        "almuerzo": (_hora(almuerzo[0]), _hora(almuerzo[1])),
    }


# ---------------------------------------------------------------------------
# Google Sheets
# ---------------------------------------------------------------------------
def _id_hoja():
    """ID de la hoja de proyectos: de PROYECTOS_SHEET_ID, del archivo local, o la crea."""
    if os.getenv("PROYECTOS_SHEET_ID"):
        return os.getenv("PROYECTOS_SHEET_ID")
    if ARCHIVO_ID.exists():
        return ARCHIVO_ID.read_text().strip()
    hoja = gcal.obtener_sheets().spreadsheets().create(body={
        "properties": {"title": TITULO},
        "sheets": [{"properties": {"title": HOJA, "gridProperties": {"frozenRowCount": 1}}}],
    }).execute()
    gcal.obtener_sheets().spreadsheets().values().update(
        spreadsheetId=hoja["spreadsheetId"], range=f"{HOJA}!A1",
        valueInputOption="RAW", body={"values": [COLUMNAS]},
    ).execute()
    ARCHIVO_ID.write_text(hoja["spreadsheetId"])
    return hoja["spreadsheetId"]


def url_hoja():
    return f"https://docs.google.com/spreadsheets/d/{_id_hoja()}/edit"


def _numero(valor, defecto=None):
    try:
        return float(str(valor).replace(",", "."))
    except (TypeError, ValueError):
        return defecto


def _leer_proyectos():
    filas = gcal.obtener_sheets().spreadsheets().values().get(
        spreadsheetId=_id_hoja(), range=f"{HOJA}!A2:J",
    ).execute().get("values", [])
    proyectos = []
    for i, fila in enumerate(filas, start=2):
        fila = fila + [""] * (len(COLUMNAS) - len(fila))
        if not fila[0].strip():
            continue
        proyectos.append({
            "fila": i,
            "nombre": fila[0].strip(),
            "prioridad": (fila[1].strip().lower() or "media"),
            "fecha_limite": fila[2].strip(),
            "horas_restantes": _numero(fila[3]),
            "max_horas_semana": _numero(fila[4]),
            "preferencia": (fila[5].strip().lower() or "cualquiera"),
            "bloque_min": int(_numero(fila[6], 60)),
            "color": fila[7].strip(),
            "activo": fila[8].strip().lower() not in {"no", "false", "0"},
            "notas": fila[9].strip(),
        })
    return proyectos


def _sugerencia(p, hoy: date):
    """Horas por semana sugeridas (cálculo en código, no del LLM)."""
    restantes, maximo = p["horas_restantes"], p["max_horas_semana"]
    semanas, vencido = None, False
    if p["fecha_limite"]:
        try:
            dias = (date.fromisoformat(p["fecha_limite"]) - hoy).days
            vencido = dias < 0
            semanas = max(dias / 7, 1)
        except ValueError:
            pass
    if restantes is not None and semanas:
        horas = restantes / semanas
    elif maximo:
        horas = maximo
    else:
        horas = HORAS_POR_PRIORIDAD.get(p["prioridad"], 4)
    if maximo:
        horas = min(horas, maximo)
    if restantes is not None:
        horas = min(horas, restantes)
    return round(horas * 2) / 2, (round(semanas, 1) if semanas else None), vencido


# ---------------------------------------------------------------------------
# Huecos libres
# ---------------------------------------------------------------------------
def _restar(ventanas, ocupado):
    """Quita el intervalo ocupado (ini, fin) de una lista de ventanas libres."""
    ini, fin = ocupado
    resultado = []
    for a, b in ventanas:
        if fin <= a or ini >= b:
            resultado.append((a, b))
            continue
        if a < ini:
            resultado.append((a, ini))
        if fin < b:
            resultado.append((fin, b))
    return resultado


def _ocupados(servicio, desde, hasta):
    ocupados = []
    for cal in ("primary", gcal.calendario_plan(servicio)):
        for e in gcal.listar_eventos(servicio, desde, hasta, cal):
            if "dateTime" not in e["start"] or e.get("transparency") == "transparent":
                continue  # eventos de todo el día y "disponible" no bloquean
            ocupados.append((datetime.fromisoformat(e["start"]["dateTime"]),
                             datetime.fromisoformat(e["end"]["dateTime"])))
    return ocupados


def _huecos(servicio, inicio: date, dias=7):
    cfg = _config()
    desde = datetime.combine(inicio, time(0), ZONA)
    hasta = desde + timedelta(days=dias)
    ocupados = _ocupados(servicio, desde, hasta)
    por_dia = {}
    for d in range(dias):
        dia = inicio + timedelta(days=d)
        if dia.weekday() not in cfg["dias"]:
            continue
        j = lambda t: datetime.combine(dia, t, ZONA)
        ventanas = [(j(cfg["inicio"]), j(cfg["almuerzo"][0])), (j(cfg["almuerzo"][1]), j(cfg["fin"]))]
        for o in ocupados:
            ventanas = _restar(ventanas, o)
        ventanas = _restar(ventanas, (datetime.min.replace(tzinfo=ZONA), _redondear_ahora()))
        ventanas = [(a, b) for a, b in ventanas if (b - a) >= timedelta(minutes=MIN_BLOQUE)]
        if ventanas:
            por_dia[dia] = ventanas
    return por_dia


def _redondear_ahora():
    """La hora actual redondeada hacia arriba a la siguiente media hora."""
    ahora = datetime.now(ZONA).replace(second=0, microsecond=0)
    extra = (-ahora.minute) % 30
    return ahora + timedelta(minutes=extra)


def _fecha(texto):
    return datetime.fromisoformat(texto.strip()).date() if "T" in texto else date.fromisoformat(texto.strip())


# ---------------------------------------------------------------------------
# Ubicación de bloques (asignación con restricciones)
# ---------------------------------------------------------------------------
def _es_preferida(ventana, preferencia, cfg):
    a, _ = ventana
    if preferencia == "mañana":
        return a.time() < cfg["almuerzo"][0]
    if preferencia == "tarde":
        return a.time() >= cfg["almuerzo"][1]
    return True


def _ubicar(huecos, pedidos, cfg):
    """Reparte los bloques de cada proyecto en los huecos, alternando días para distribuirlos.
    pedidos: lista de (proyecto_dict, minutos) ya ordenada por prioridad."""
    huecos = {d: list(v) for d, v in huecos.items()}
    dias = sorted(huecos)
    bloques, sin_ubicar = [], {}
    for n, (p, minutos) in enumerate(pedidos):
        bloque = max(MIN_BLOQUE, min(p["bloque_min"] or 60, 240))
        restante = minutos
        inicio_ronda = n % len(dias) if dias else 0
        # Pasadas de más a menos exigente: primero bloques completos en el horario preferido,
        # después completos en cualquier horario y, solo al final, pedazos más cortos.
        for permitir_cualquiera, completo in ((False, True), (True, True), (False, False), (True, False)):
            puso_algo = True
            while restante >= MIN_BLOQUE and puso_algo:
                puso_algo = False
                for k in range(len(dias)):
                    if restante < MIN_BLOQUE:
                        break
                    dia = dias[(inicio_ronda + k) % len(dias)]
                    for idx, (a, b) in enumerate(huecos[dia]):
                        if not permitir_cualquiera and not _es_preferida((a, b), p["preferencia"], cfg):
                            continue
                        deseado = min(bloque, restante)
                        disponible = int((b - a).total_seconds() // 60)
                        if completo and disponible < deseado:
                            continue
                        largo = min(deseado, disponible)
                        largo -= largo % 30
                        if largo < MIN_BLOQUE:
                            continue
                        fin = a + timedelta(minutes=largo)
                        bloques.append({"proyecto": p["nombre"], "inicio": a, "fin": fin, "color": p["color"]})
                        huecos[dia][idx] = (fin, b)
                        restante -= largo
                        puso_algo = True
                        break
            if restante < MIN_BLOQUE:
                break
        if restante >= MIN_BLOQUE:
            sin_ubicar[p["nombre"]] = restante / 60
    bloques.sort(key=lambda x: x["inicio"])
    return bloques, sin_ubicar


def _texto_bloque(b):
    return f"{b['inicio']:%a %d %H:%M}-{b['fin']:%H:%M} {b['proyecto']}"


# ---------------------------------------------------------------------------
# Herramientas para el LLM
# ---------------------------------------------------------------------------
def ver_proyectos() -> str:
    """Lista los proyectos del usuario desde su hoja de Google Sheets, con las horas por semana
    sugeridas (calculadas en código según horas restantes, fecha límite, máximo y prioridad).
    Úsala antes de recomendar o planear la semana.
    """
    try:
        hoy = datetime.now(ZONA).date()
        datos = []
        for p in _leer_proyectos():
            sugerencia, semanas, vencido = _sugerencia(p, hoy)
            datos.append({k: v for k, v in {
                "proyecto": p["nombre"], "prioridad": p["prioridad"], "fecha_limite": p["fecha_limite"],
                "horas_restantes": p["horas_restantes"], "max_horas_semana": p["max_horas_semana"],
                "preferencia": p["preferencia"], "bloque_min": p["bloque_min"], "activo": p["activo"],
                "notas": p["notas"], "sugerencia_horas_semana": sugerencia if p["activo"] else 0,
                "semanas_hasta_limite": semanas, "fecha_limite_vencida": vencido or None,
            }.items() if v not in (None, "")})
        return json.dumps({"hoja": url_hoja(), "proyectos": datos}, ensure_ascii=False)
    except Exception as e:
        return f"Error al leer los proyectos: {e}"


def guardar_proyecto(
    nombre: str,
    prioridad: str = "",
    fecha_limite: str = "",
    horas_restantes: float = -1,
    max_horas_semana: float = -1,
    preferencia: str = "",
    bloque_min: int = -1,
    color: str = "",
    activo: str = "",
    notas: str = "",
) -> str:
    """Crea un proyecto o actualiza uno existente (por nombre) en la hoja de proyectos.
    Solo cambia los campos que se indiquen. SOLO usar después de que el usuario confirme los datos.

    Args:
        nombre: nombre del proyecto, ej. "Tesis"
        prioridad: alta, media o baja
        fecha_limite: fecha de entrega en formato AAAA-MM-DD (opcional)
        horas_restantes: horas de trabajo que le faltan al proyecto. -1 = no cambiar
        max_horas_semana: máximo de horas por semana que el usuario quiere darle. -1 = no cambiar
        preferencia: mañana, tarde o cualquiera
        bloque_min: duración preferida de cada bloque en minutos (30 a 240). -1 = no cambiar
        color: nombre del color de los bloques (lavanda, salvia, uva, flamenco, banana, mandarina,
            pavo real, grafito, arandano, albahaca, tomate)
        activo: "sí" para incluirlo en la planificación, "no" para pausarlo
        notas: comentarios libres
    """
    try:
        from herramientas import COLORES, _color_id
        if prioridad and prioridad.lower() not in PRIORIDADES:
            return "Prioridad inválida: usa alta, media o baja."
        if preferencia and preferencia.lower() not in PREFERENCIAS:
            return "Preferencia inválida: usa mañana, tarde o cualquiera."
        if fecha_limite:
            date.fromisoformat(fecha_limite)
        if color and not _color_id(color):
            return f"Color desconocido: '{color}'. Usa uno de: {', '.join(COLORES)}."
        if bloque_min != -1 and not 30 <= bloque_min <= 240:
            return "bloque_min debe estar entre 30 y 240 minutos."

        existentes = {p["nombre"].lower(): p for p in _leer_proyectos()}
        actual = existentes.get(nombre.strip().lower())
        fila = [""] * len(COLUMNAS)
        if actual:
            fila = [actual["nombre"], actual["prioridad"], actual["fecha_limite"],
                    "" if actual["horas_restantes"] is None else actual["horas_restantes"],
                    "" if actual["max_horas_semana"] is None else actual["max_horas_semana"],
                    actual["preferencia"], actual["bloque_min"], actual["color"],
                    "sí" if actual["activo"] else "no", actual["notas"]]
        else:
            fila = [nombre.strip(), "media", "", "", "", "cualquiera", 60, "", "sí", ""]
        for i, valor in [(1, prioridad.lower()), (2, fecha_limite), (5, preferencia.lower()),
                         (7, color), (8, activo), (9, notas)]:
            if valor:
                fila[i] = valor
        for i, valor in [(3, horas_restantes), (4, max_horas_semana), (6, bloque_min)]:
            if valor != -1:
                fila[i] = valor

        hojas = gcal.obtener_sheets().spreadsheets().values()
        if actual:
            hojas.update(spreadsheetId=_id_hoja(), range=f"{HOJA}!A{actual['fila']}",
                         valueInputOption="USER_ENTERED", body={"values": [fila]}).execute()
            return f"Proyecto actualizado: {fila[0]}"
        hojas.append(spreadsheetId=_id_hoja(), range=f"{HOJA}!A1",
                     valueInputOption="USER_ENTERED", body={"values": [fila]}).execute()
        return f"Proyecto creado: {fila[0]}"
    except ValueError:
        return "Fecha límite inválida: usa el formato AAAA-MM-DD."
    except Exception as e:
        return f"Error al guardar el proyecto: {e}"


def horas_libres(fecha_inicio: str) -> str:
    """Calcula los huecos libres del usuario durante 7 días desde fecha_inicio, dentro de su
    horario de planificación y sin choques con eventos de sus calendarios.

    Args:
        fecha_inicio: primer día a revisar en formato AAAA-MM-DD (normalmente un lunes)
    """
    try:
        huecos = _huecos(gcal.obtener_servicio(), _fecha(fecha_inicio))
        dias, total = [], 0
        for dia, ventanas in sorted(huecos.items()):
            horas = sum((b - a).total_seconds() for a, b in ventanas) / 3600
            total += horas
            dias.append({"dia": dia.isoformat(), "horas": round(horas, 1),
                         "huecos": [f"{a:%H:%M}-{b:%H:%M}" for a, b in ventanas]})
        return json.dumps({"total_horas_libres": round(total, 1), "dias": dias}, ensure_ascii=False)
    except Exception as e:
        return f"Error al calcular las horas libres: {e}"


def proponer_plan_semanal(fecha_inicio: str, asignacion: str) -> str:
    """Ubica en el calendario (sin crearlos todavía) los bloques de trabajo de cada proyecto
    para 7 días desde fecha_inicio. El código busca huecos libres, respeta la preferencia de
    horario y el tamaño de bloque de cada proyecto, y reparte los bloques entre los días.
    Devuelve un plan_id para agendarlo después con agendar_plan, si el usuario lo confirma.

    Args:
        fecha_inicio: primer día del plan en formato AAAA-MM-DD (normalmente un lunes)
        asignacion: JSON con las horas de la semana por proyecto, ej. {"Tesis": 8, "Curso IA": 4}
    """
    try:
        horas = json.loads(asignacion)
        if not isinstance(horas, dict) or not horas:
            return 'asignacion debe ser un JSON como {"Tesis": 8, "Curso IA": 4}.'
        proyectos = {p["nombre"].lower(): p for p in _leer_proyectos()}
        desconocidos = [n for n in horas if n.lower() not in proyectos]
        if desconocidos:
            return f"Proyectos que no están en la hoja: {', '.join(desconocidos)}. Créalos primero."
        pedidos = []
        for nombre, h in horas.items():
            h = _numero(h, 0)
            if h > 0:
                pedidos.append((proyectos[nombre.lower()], int(round(h * 2)) * 30))
        pedidos.sort(key=lambda x: (PRIORIDADES.get(x[0]["prioridad"], 1), x[0]["fecha_limite"] or "9999"))

        cfg = _config()
        huecos = _huecos(gcal.obtener_servicio(), _fecha(fecha_inicio))
        libres = sum((b - a).total_seconds() for v in huecos.values() for a, b in v) / 3600
        bloques, sin_ubicar = _ubicar(huecos, pedidos, cfg)

        plan_id = uuid.uuid4().hex[:6]
        _PLANES[plan_id] = {"bloques": bloques, "agendado": False}
        resumen = {}
        for b in bloques:
            resumen[b["proyecto"]] = resumen.get(b["proyecto"], 0) + (b["fin"] - b["inicio"]).total_seconds() / 3600
        return json.dumps({
            "plan_id": plan_id,
            "horas_libres_semana": round(libres, 1),
            "horas_por_proyecto": {k: round(v, 1) for k, v in resumen.items()},
            "horas_sin_ubicar": {k: round(v, 1) for k, v in sin_ubicar.items()} or None,
            "bloques": [{"proyecto": b["proyecto"], "inicio": b["inicio"].isoformat(),
                         "fin": b["fin"].isoformat()} for b in bloques],
        }, ensure_ascii=False)
    except json.JSONDecodeError:
        return 'asignacion debe ser un JSON como {"Tesis": 8, "Curso IA": 4}.'
    except Exception as e:
        return f"Error al proponer el plan: {e}"


def agendar_plan(plan_id: str) -> str:
    """Crea en el calendario 'Plan IA' todos los bloques de un plan propuesto con
    proponer_plan_semanal. Antes de crear cada bloque verifica de nuevo que el hueco siga libre.
    SOLO usar después de que el usuario haya confirmado explícitamente ese plan.

    Args:
        plan_id: id devuelto por proponer_plan_semanal
    """
    plan = _PLANES.get(plan_id)
    if not plan:
        return "No encuentro ese plan (pudo perderse al reiniciar el bot). Propón el plan de nuevo."
    if plan["agendado"]:
        return "Ese plan ya fue agendado; no lo vuelvo a crear."
    try:
        from herramientas import _color_id
        servicio = gcal.obtener_servicio()
        bloques = plan["bloques"]
        if not bloques:
            return "El plan no tiene bloques."
        ocupados = _ocupados(servicio, bloques[0]["inicio"], bloques[-1]["fin"])
        creados, omitidos = [], []
        for b in bloques:
            if any(b["inicio"] < fin and ini < b["fin"] for ini, fin in ocupados):
                omitidos.append(_texto_bloque(b))  # algo se agendó en ese hueco mientras tanto
                continue
            gcal.crear_evento(
                servicio, b["proyecto"], b["inicio"], b["fin"],
                f"Bloque de planificación semanal (plan {plan_id}).",
                color_id=_color_id(b["color"]) if b["color"] else None,
                propiedades={"proyecto": b["proyecto"], "plan": plan_id},
            )
            creados.append(_texto_bloque(b))
        plan["agendado"] = True
        texto = f"Bloques creados en Plan IA: {len(creados)}."
        if omitidos:
            texto += f" Omitidos porque el hueco ya no estaba libre: {'; '.join(omitidos)}."
        return texto
    except Exception as e:
        return f"Error al agendar el plan: {e}"


def avance_proyectos(fecha_inicio: str, fecha_fin: str) -> str:
    """Suma las horas agendadas por proyecto (bloques creados con la planificación) en un rango
    de fechas. Sirve para revisar cómo va la semana y ajustar la siguiente.

    Args:
        fecha_inicio: inicio del rango en formato AAAA-MM-DD
        fecha_fin: fin del rango (inclusive) en formato AAAA-MM-DD
    """
    try:
        servicio = gcal.obtener_servicio()
        desde = datetime.combine(_fecha(fecha_inicio), time(0), ZONA)
        hasta = datetime.combine(_fecha(fecha_fin), time(0), ZONA) + timedelta(days=1)
        ahora = datetime.now(ZONA)
        totales = {}
        for e in gcal.listar_eventos(servicio, desde, hasta, gcal.calendario_plan(servicio)):
            proyecto = e.get("extendedProperties", {}).get("private", {}).get("proyecto")
            if not proyecto or "dateTime" not in e["start"]:
                continue
            ini = datetime.fromisoformat(e["start"]["dateTime"])
            fin = datetime.fromisoformat(e["end"]["dateTime"])
            t = totales.setdefault(proyecto, {"agendadas": 0, "ya_pasaron": 0})
            horas = (fin - ini).total_seconds() / 3600
            t["agendadas"] += horas
            if fin <= ahora:
                t["ya_pasaron"] += horas
        return json.dumps({k: {kk: round(vv, 1) for kk, vv in v.items()} for k, v in totales.items()},
                          ensure_ascii=False) if totales else "No hay bloques de proyectos en ese rango."
    except Exception as e:
        return f"Error al calcular el avance: {e}"
