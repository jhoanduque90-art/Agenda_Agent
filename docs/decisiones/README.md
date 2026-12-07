# Registro de decisiones (ADR)

Un **ADR** (*Architecture Decision Record*) es una nota corta que explica **por qué** se tomó una
decisión, qué alternativas había y qué consecuencias trae. El código dice *qué* hace el sistema;
los ADR dicen *por qué* se hizo así.

> ✏️ Estas primeras decisiones se redactaron a partir del código. Revisa el **Contexto** de cada
> una y ajústalo con tus razones reales: es la parte que más se aprende escribiendo.

| # | Decisión | Estado |
|---|----------|--------|
| [ADR-001](ADR-001-gemini-como-llm.md) | Gemini como LLM y para transcribir la voz | Aceptada |
| [ADR-002](ADR-002-telegram-como-interfaz.md) | Telegram como interfaz, en modo *polling* | Aceptada |
| [ADR-003](ADR-003-calendario-plan-ia.md) | Calendario aparte "Plan IA" para los eventos del agente | Aceptada |
| [ADR-004](ADR-004-confirmacion-humana.md) | Confirmación humana antes de modificar el calendario | Aceptada |
| [ADR-005](ADR-005-oauth-escritorio.md) | OAuth de aplicación de escritorio con `token.json` local | Aceptada |
| [ADR-006](ADR-006-capa-llm-multiproveedor.md) | Capa `llm.py` para cambiar de proveedor de LLM | Aceptada |
| [ADR-007](ADR-007-planificacion-semanal.md) | Planificación semanal: el código calcula, el LLM conversa | Aceptada |
| [ADR-008](ADR-008-recordatorios-google-tasks.md) | Recordatorios sueltos en Google Tasks | Aceptada |
| [ADR-009](ADR-009-avisos-telegram.md) | Avisos a la hora exacta por Telegram | Aceptada |

**Cómo agregar una:** copia [ADR-000-plantilla.md](ADR-000-plantilla.md), usa el siguiente número
y no borres las antiguas: si una decisión cambia, crea un ADR nuevo y marca el viejo como
*Reemplazada por ADR-00X*.
