# 03 · Qué revisar y posibles mejoras

_Revisión del código: 2026-12-01 · No se ha modificado ningún archivo de código._

Prioridad: 🔴 alta (puede romper el bot o tocar tu calendario sin querer) · 🟠 media · 🟢 baja

---

## 1. ✅ Qué revisar (errores encontrados)

| # | Prioridad | Problema | Dónde | Qué pasa |
|---|-----------|----------|-------|----------|
| 1 | 🔴 | Los reintentos pueden **duplicar acciones** | `bot.py:80-91` | Si Gemini falla *después* de crear o borrar un evento, `con_reintentos` reenvía tu mensaje. La librería solo guarda el historial cuando todo sale bien, así que el modelo no sabe que ya actuó y puede repetirlo |
| 2 | 🔴 | El bot **se cuelga** si vence el permiso de Google | `gcal.py:19-24` | Con `token.json` inválido abre `run_local_server`, que espera un navegador para siempre. Si el refresh token fue revocado, `creds.refresh()` lanza un error sin manejar. En modo "Prueba", Google lo vence cada 7 días |
| 3 | 🔴 | Rutas **relativas** de `token.json` y `credentials.json` | `gcal.py:17,23,25` | Solo funcionan si inicias el bot desde la carpeta del proyecto. Desde otra carpeta, un acceso directo o el Programador de tareas, termina en el cuelgue del punto 2 |
| 4 | 🔴 | La **confirmación** solo la exige el prompt | `bot.py:31-43` | Nada en el código impide que el modelo borre un evento del calendario Principal sin preguntar. Los modelos pequeños (`flash-lite`) se saltan instrucciones con más frecuencia |
| 5 | 🟠 | El historial **crece sin límite** | `bot.py:106` | Cada mensaje reenvía toda la conversación, incluidos los JSON de eventos: más tokens y la cuota se agota antes. Además se pierde al reiniciar el bot |
| 6 | 🟠 | **Mensajes de error engañosos** | `bot.py:89-122` | Red caída, clave inválida o modelo mal escrito terminan en "Gemini está saturado". El límite *por minuto* se reporta como "cuota diaria" |
| 7 | 🟢 | **Editar un mensaje** de Telegram da error | `bot.py:130` | En mensajes editados, `update.message` es `None` y `update.message.text` falla |
| 8 | 🟢 | Respuestas de **más de 4096 caracteres** fallan | `bot.py:124` | Límite de Telegram, posible con listados largos de eventos |
| 9 | 🟢 | Eventos de **todo el día** al editar | `herramientas.py:152-165` | Mezcla `date` y `dateTime` → error 400 de Google (se atrapa, pero el cambio no se hace) |
| 10 | 🟢 | `setdefault` crea una conversación en cada mensaje | `bot.py:106` | `nueva_conversacion()` se ejecuta siempre y se descarta |
| 11 | 🟢 | Llamadas repetidas a Google | `herramientas.py:44-46` | Se reconstruye el servicio y se busca "Plan IA" en cada herramienta. Solo se lee la primera página de calendarios (riesgo de duplicar "Plan IA" si hay más de 100) |
| 12 | 🟢 | `requirements.txt` en **UTF-16** | `requirements.txt` | `pip` lo lee bien, pero git lo trata como binario y no muestra sus cambios |

### Revisión manual pendiente (no se ve en el código)

- [ ] ¿La app de Google Cloud está en modo **Prueba** o **En producción**? (afecta el punto 2)
- [ ] ¿El modelo `gemini-3.5-flash-lite` sigue disponible y respeta bien las reglas de confirmación?
- [ ] Prueba a pedirle que borre algo **sin** confirmar ("borra todo lo de mañana") y verifica que pregunte.
- [ ] Revisa en Google Calendar que no haya eventos duplicados en "Plan IA".

---

## 2. 💡 Posibles mejoras

### 2.1 Siguiendo los patrones agénticos

| Patrón | Mejora | Para qué |
|--------|--------|----------|
| **Reflection** | Antes de mostrar el plan, una segunda llamada al LLM que lo revise: choques, horario 8-20, almuerzo, horas imposibles | Menos propuestas erróneas; es el patrón que más fácil puedes practicar aquí |
| **Reflection con datos** | Validar en **código** (no con el LLM) que el plan no choque con `ver_eventos` | Es validación "dura": no depende de que el modelo obedezca |
| **Tool Use seguro** | Que `crear/editar/eliminar` no se ejecuten directo, sino que guarden una **acción pendiente** que solo se ejecuta cuando el código detecta tu "sí" (o un botón de Telegram ✅/❌) | Convierte la regla del prompt en una garantía (punto 4) |
| **Tool Use** | Herramienta `buscar_hueco_libre(fecha, duracion)` calculada en Python | El LLM es malo sumando horas; el código no se equivoca |
| **Planning** | Separar: (1) el LLM arma un plan estructurado en JSON → (2) el código lo valida → (3) el LLM lo presenta | Ves y pruebas cada paso por separado |
| **Multi-agent** (para aprender) | Agente "planificador" + agente "revisor" + agente "ejecutor" | Útil para estudiar el patrón; para este tamaño de proyecto, un solo agente bien hecho es suficiente |
| **Memoria** | Guardar preferencias (horarios, duración típica del gimnasio) en un archivo o SQLite | Personalización entre conversaciones |

### 2.2 Ingeniería y operación

| Mejora | Por qué |
|--------|---------|
| Registro (`logging`) de cada mensaje, herramienta llamada, argumentos y resultado | Saber **qué hizo el agente y por qué** cuando algo sale mal: es la base para evaluar agentes |
| Rutas absolutas basadas en `Path(__file__).parent` | Corrige el punto 3 |
| Si el token falla: avisar por Telegram en lugar de abrir el navegador | Corrige el cuelgue del punto 2 |
| Limitar el historial (últimos N turnos) o reiniciarlo cada día | Corrige el punto 5 |
| No reintentar llamadas que pudieron ejecutar herramientas | Corrige el punto 1 |
| Manejador de errores de Telegram (`app.add_error_handler`) | Errores visibles y controlados |
| Usar `update.effective_message` | Corrige el punto 7 |
| Pruebas: un conjunto de frases de ejemplo con el resultado esperado (*evals*) | Comprobar que un cambio de prompt o de modelo no empeora el agente |
| Ejecutarlo como servicio (Programador de tareas, NSSM o un servidor en la nube) | Que funcione sin tener una ventana abierta |
| Publicar la app de Google Cloud o usar una cuenta de servicio | Evitar el vencimiento cada 7 días |
| Guardar `requirements.txt` en UTF-8 | Que git muestre los cambios |
| Soportar archivos de audio (no solo notas de voz) y fotos (p. ej. una foto de un horario) | Más formas de usarlo |

---

## 3. ➡️ Siguientes pasos sugeridos (en orden)

1. [ ] Corregir los 🔴 puntos 2 y 3 (token y rutas): son los que más probablemente te van a fallar esta semana.
2. [ ] Corregir el punto 1 (duplicados).
3. [ ] Implementar la confirmación por código o con botones (punto 4 / Tool Use seguro).
4. [ ] Agregar `logging` para ver el razonamiento y las herramientas que usa.
5. [ ] Crear 10-15 frases de prueba (*evals*) y ejecutarlas antes de cada cambio.
6. [ ] Experimentar con **Reflection** como primer patrón nuevo.
