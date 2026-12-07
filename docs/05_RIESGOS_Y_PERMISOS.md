# 05 · Riesgos y permisos

> En un agente lo peligroso no es lo que **dice**, sino lo que **hace** con sus herramientas.
> Este documento define qué puede tocar Agenda Bot y cómo se controla.

## Permisos

| Recurso | Permiso | Cómo se obtiene | Alcance |
|---------|---------|-----------------|---------|
| Telegram | Recibir y enviar mensajes como el bot | `TELEGRAM_TOKEN` | Solo atiende a `ALLOWED_USER_ID` |
| Gemini | Enviar texto, audio e historial al modelo | `GEMINI_API_KEY` | Los mensajes salen hacia la API de Google |
| Otro LLM (opcional) | Enviar texto e historial al modelo | `LLM_API_KEY` | Los mensajes salen hacia ese proveedor (con Ollama no salen de tu PC) |
| Google Calendar | Lectura y escritura (`auth/calendar`) | OAuth: `credentials.json` + `token.json` | **Todos** tus calendarios: el código limita el uso a "Principal" y "Plan IA" |
| Google Tasks | Lectura y escritura de tareas (`auth/tasks`) | El mismo OAuth | Todas tus listas de tareas; el código usa solo "Mis tareas" |
| Google Sheets / Drive | Solo archivos creados por el bot (`auth/drive.file`) | El mismo OAuth | La hoja "Agenda Bot - Proyectos". No ve ni modifica tus otras hojas |

## Matriz de riesgos

| Riesgo | Probabilidad | Impacto | Control actual | Control posible |
|--------|--------------|---------|----------------|-----------------|
| Crea un evento con hora o día equivocado (p. ej. por una mala transcripción) | Media | Bajo | Muestra lo que entendió del audio y propone antes de crear | Validar el plan en código antes de mostrarlo |
| Borra o cambia un evento real del calendario Principal | Baja | Alto | Regla del prompt: confirmación y aviso especial | Confirmación con botones, verificada en código |
| Actúa sin confirmación | Baja | Medio/Alto | Regla del prompt | Acciones pendientes que solo ejecuta el código tras el "sí" |
| Otra persona usa el bot | Muy baja | Alto | Filtro por `ALLOWED_USER_ID` | — |
| Envía una invitación a un correo equivocado (p. ej. dictado por voz) | Media | Medio: el correo ya no se puede retirar | Validación de formato en código + confirmación de la lista en el prompt | Mostrar los correos con botones ✅/❌ verificados en código |
| Un cambio o borrado notifica a invitados sin que lo esperes | Baja | Bajo/Medio | El prompt avisa antes de mover o borrar reuniones con invitados | — |
| Agenda muchos bloques de golpe con un plan mal ajustado | Media | Bajo/Medio | El plan se muestra completo y se confirma; el código re-verifica cada hueco; no se agenda dos veces el mismo plan | Borrado de un plan completo por `plan_id` |
| Se filtran las claves | Baja | Alto | `.gitignore` | Rotar claves (ver el manual, sección 7) |
| Se agota la cuota de Gemini | Media | Bajo | Mensaje de aviso | Modelo de respaldo |
| Vence el permiso de Google | Alta en modo "Prueba" | Medio | — | Publicar la app de OAuth o avisar por Telegram |

## Privacidad

- Los mensajes y los títulos de tus eventos se envían al **proveedor de LLM configurado** (Gemini por defecto);
  las notas de voz, siempre a Gemini. Con Ollama el texto se procesa en tu propio PC.
- El historial vive solo en la memoria del proceso; no se guarda en disco.
- Los correos de los invitados se envían a Gemini (como parte de la conversación) y a Google Calendar.
  Cada invitado ve tu correo y los correos de los demás invitados.
- `token.json` da acceso completo a tu Google Calendar: trátalo como una contraseña.

## Principio aplicado

**Mínimo privilegio y humano en el ciclo:** el agente lee sin pedir permiso, pero toda acción que
modifica datos debe pasar por tu confirmación. Los eventos nuevos van a un calendario aparte
("Plan IA") para limitar el impacto de un error.
