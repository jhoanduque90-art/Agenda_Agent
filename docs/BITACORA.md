# Bitácora — Agenda Bot

> Registro de lo que se hace en el proyecto. Las entradas nuevas van arriba.

---

## 2026-12-01 22:50 — Documentación del agente

**Qué se pidió:** diagrama del flujo agéntico, manual de usuario, archivo de revisión y mejoras.

**Qué se hizo:**
1. Se creó la carpeta `docs/` con:
   - `01_FLUJO_AGENTICO.md` — diagramas (flujo, secuencia, autonomía), bloques de construcción y patrones.
   - `02_MANUAL_DE_USUARIO.md` — tecnologías, configuración de Telegram, Gemini y Google Cloud, uso y problemas comunes.
   - `03_REVISAR_Y_MEJORAS.md` — 12 hallazgos de la revisión de código, mejoras y siguientes pasos.
2. No se modificó código ni `.gitignore`. La documentación **sí** debe versionarse en git.

**Supuestos:** los pasos de configuración se reconstruyeron a partir de los archivos del proyecto; revisar el manual por si algo se hizo distinto.

---

## 2026-12-01 21:58 — Revisión de código

- Se revisaron `bot.py`, `gcal.py`, `herramientas.py`, `requirements.txt`, `.gitignore` e historial de git.
- Compila sin errores; los secretos nunca se subieron a git.
- Hallazgos detallados en `03_REVISAR_Y_MEJORAS.md`.
