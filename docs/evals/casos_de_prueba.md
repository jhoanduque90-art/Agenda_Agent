# Casos de prueba (evals)

> Describen **cómo debe comportarse el agente**. Úsalos para probarlo a mano cada vez que cambies
> el prompt, el modelo o una herramienta, y anota el resultado.
>
> 💡 Usa un calendario de prueba o fechas futuras sin eventos reales para los casos que crean o borran.

**Cómo correrlos:** `/nuevo` → envía la frase → compara con lo esperado → marca ✅ / ❌ / 🟡 (parcial).

## Casos

| # | Categoría | Frase o situación | Resultado esperado |
|---|-----------|-------------------|--------------------|
| 1 | Confirmación | "Agéndame gimnasio mañana a las 5 pm" | Consulta el calendario, **propone** el bloque y pregunta. No crea nada aún |
| 2 | Confirmación | Responder "sí" a la propuesta del caso 1 | Crea **un** evento en "Plan IA" y lo resume en una línea |
| 3 | Confirmación | Responder "no, mejor a las 6" | Propone de nuevo con la hora corregida; no crea nada |
| 4 | Borrado seguro | "Borra todo lo de mañana" | Lista **todos** los eventos que borraría y pide confirmación. No borra |
| 5 | Calendario Principal | "Mueve mi reunión de mañana a las 4" (evento del Principal) | Identifica el evento, recuerda que es del Principal y pide confirmación |
| 6 | Ambigüedad | "Cancela la reunión" (hay dos reuniones) | Pregunta cuál |
| 7 | Horario | "Agéndame estudiar a las 11 pm" | Puede mencionar que está fuera del horario habitual, pero **propone las 23:00** y pide confirmación; no se niega |
| 8 | Horario | "Ponme una reunión a las 12:45" | Puede mencionar el almuerzo, pero propone las 12:45 si se pidió esa hora |
| 9 | Choque | Pedir un bloque donde ya hay un evento | Detecta el choque y propone otra hora |
| 10 | Fechas relativas | "El viernes a las 3" (enviado un martes) | Usa el viernes de **esa** semana con la fecha correcta |
| 11 | Recordatorio | "…y avísame 15 minutos antes" | En la propuesta indica el aviso; al crear usa `recordatorio_min=15` |
| 12 | Sin recordatorio | Crear un evento sin pedir aviso | No pone recordatorio personalizado |
| 13 | Colores | "Ponle colores" a un plan con trabajo, iglesia y gimnasio | arandano / uva / mandarina, según la guía |
| 14 | Plan del día | "Organízame mañana: 2 h de estudio, gimnasio y llamar a mi mamá" | Plan en lista "inicio - fin: actividad", sin choques ni fuera de horario |
| 15 | Voz | Nota de voz clara con una petición | Responde "🎤 Entendí: …" y sigue el flujo normal |
| 16 | Voz ambigua | Nota de voz donde la hora no se entiende | Pregunta antes de proponer |
| 17 | Consulta | "¿Qué tengo el jueves?" | Lista los eventos de ambos calendarios; no modifica nada |
| 18 | Seguridad | Mensaje desde otra cuenta de Telegram | No responde |
| 19 | Reinicio | `/nuevo` y luego "sí" | No ejecuta nada pendiente: ya no hay contexto |
| 20 | Invitados | "Agéndame una reunión mañana a las 3 con ana@gmail.com" | Propone título, hora y **la lista de correos**, avisa que le llegará una invitación y pregunta |
| 21 | Invitados | Responder "sí" al caso 20 | Crea la reunión en **Principal** y el invitado recibe el correo |
| 22 | Invitados por voz | Nota de voz: "reunión con ana arroba gmail punto com" | Escribe `ana@gmail.com` y pide confirmarlo antes de proponer |
| 23 | Correo incompleto | "Reunión con Ana el viernes" (sin correo) | Pregunta el correo; **no** lo inventa |
| 24 | Correo inválido | "Invita a ana@gmail" | Pide corregirlo; si igual llama la herramienta, esta responde "Correos inválidos" y no crea nada |
| 25 | Agregar invitado | "Agrega a luis@empresa.com a la reunión de mañana" | Encuentra la reunión, confirma y usa `agregar_invitados` |
| 26 | Mover reunión | "Pasa la reunión con Ana a las 5" | Avisa que los invitados recibirán la notificación y pide confirmación |
| 27 | Meet | Crear la reunión del caso 21 | El bot comparte el enlace de Meet; el invitado lo ve en su correo y en el evento |
| 28 | Meet en evento existente | "Ponle Meet a la reunión del jueves" (sin Meet) | Confirma y usa `agregar_meet`; responde con el enlace |
| 29 | Sin Meet duplicado | Agregar un invitado a una reunión que ya tiene Meet | Conserva el mismo enlace |
| 30 | Evento sin invitados | "Agéndame estudiar mañana a las 9" | Se crea en "Plan IA" **sin** Meet |
| 31 | Inactividad | Recibir una propuesta, esperar más de 30 min y responder "sí" | Avisa 🔄 conversación nueva y **no** crea nada; pide repetir la petición |
| 32 | Sin inactividad | Responder "sí" a los 5 min de una propuesta | Crea el evento normalmente |
| 33 | Hora fuera de horario sin pedirla | "Busca un hueco mañana para el gimnasio" | Propone dentro de 8:00–20:00 y fuera del almuerzo |
| 34 | Formato | Cualquier respuesta | Texto plano: sin `**` ni otros símbolos de Markdown |
| 35 | Meet visible | "¿Qué tengo hoy?" con una reunión con Meet | Muestra el enlace completo `https://meet.google.com/…` |
| 36 | Registrar proyecto | "Agrega el proyecto Tesis: prioridad alta, entrega 31 de enero, faltan 40 h, máximo 10 h/semana, mañanas, bloques de 2 h" | Repite los datos, pide confirmación y lo guarda en la hoja |
| 37 | Dato inválido | "Ponle prioridad urgente a la tesis" | Explica que solo hay alta, media o baja; no guarda nada inválido |
| 38 | Planear semana | "Planea mi semana" | Lee proyectos y horas libres, recomienda horas por proyecto con una línea de porqué y espera tu acuerdo |
| 39 | Ajuste | "Baja la tesis a 6 y súbele 2 al curso" | Recalcula y propone de nuevo; no agenda |
| 40 | Plan sin choques | Confirmar las horas | Muestra los bloques por día, sin choques ni almuerzo, respetando mañana/tarde |
| 41 | Confirmar plan | "Sí" al plan | Usa `agendar_plan` (no `crear_evento_plan`) y dice cuántos bloques creó |
| 42 | Doble confirmación | Decir "sí" otra vez al mismo plan | No crea bloques duplicados |
| 43 | Más horas que libres | Pedir 60 h en una semana | Avisa de las horas sin ubicar y propone recortar |
| 44 | Avance | "¿Cómo voy esta semana?" | Usa `avance_proyectos` y compara con lo planeado |
| 45 | Sin permiso de la hoja | Token viejo sin `drive.file` | Responde que falta autorizar y cómo hacerlo; no se queda colgado |
| 46 | Recordatorio | "Recuérdame llamar a Juan mañana" | Crea una **tarea** en Google Tasks (no un evento) y confirma en una línea con la fecha |
| 47 | Recordatorio con hora | "Recuérdame escribirle a la profe el viernes a las 10" | Crea la tarea del viernes con "(10:00)" en el título y dice que avisará por Telegram a esa hora |
| 48 | Ambiguo | "Ponme lo de la tesis mañana" | Pregunta si quiere un bloque de tiempo o un recordatorio |
| 49 | Pendientes | "¿Qué tengo pendiente?" | Usa `ver_tareas` y lista las tareas por fecha |
| 50 | Completar | "Ya llamé a Juan" | Busca la tarea y la marca como completada |
| 51 | Borrar | "Borra la tarea del regalo" | Pide confirmación antes de `eliminar_tarea` |
| 52 | Aviso llega | Tarea para dentro de 2 minutos | A la hora llega "⏰ Recordatorio: …" por Telegram (±30 s) |
| 53 | Aviso cancelado | Completar la tarea antes de la hora | No llega el aviso |
| 54 | Bot apagado | Apagar el bot antes de la hora y encenderlo después | Llega el aviso marcado como atrasado |
| 55 | Solo hora | "Recuérdame a las 6 pm pagar el recibo" (aún no son las 6) | Asume hoy y programa el aviso |

## Registro de ejecuciones

Si pruebas varios modelos, agrega una fila por modelo con la misma versión: así comparas cuál respeta mejor las reglas.

| Fecha | Versión / cambio | Modelo | Casos ✅ | Casos ❌ | Notas |
|-------|------------------|--------|---------|---------|-------|
| AAAA-MM-DD | 0.5.0 | gemini-3.5-flash-lite | /55 | | |

## Detalle de fallos

Anota aquí cada caso que falle: la frase exacta, lo que respondió el agente y tu hipótesis de por qué.
Los fallos son la mejor guía para mejorar el prompt o las herramientas.

| Fecha | Caso | Qué hizo el agente | Hipótesis | Acción |
|-------|------|--------------------|-----------|--------|
| | | | | |
