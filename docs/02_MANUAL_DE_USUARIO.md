# 02 · Manual de usuario — Cómo crear Agenda Bot desde cero

> Asistente personal de agenda por **Telegram**, que entiende texto y notas de voz con **Gemini**
> y administra tu **Google Calendar**.

---

## 1. ¿Qué hace?

- Le escribes o le mandas un audio por Telegram: *"mañana a las 3 tengo reunión con Ana, avísame 15 min antes"*.
- Revisa tu calendario para no cruzar horarios, te **propone** el plan y, cuando dices *"sí"*, lo agenda.
- También edita y elimina eventos (siempre preguntando antes), pone colores por categoría y recordatorios.
- Crea sus eventos en un calendario aparte llamado **"Plan IA"**, para no mezclarlos con los tuyos.

---

## 2. Tecnologías usadas

| Tecnología | Versión | Para qué sirve en el proyecto |
|------------|---------|-------------------------------|
| **Python** | 3.13 (recomendado) | Lenguaje del bot |
| **venv** (`Agente_Agenda/`) | — | Entorno virtual: aísla las librerías del proyecto |
| **python-telegram-bot** | 22.8 | Recibir y enviar mensajes de Telegram (modo *polling*) |
| **google-genai** | 3.6.1 | SDK oficial de Gemini: chat, herramientas (function calling) y audio |
| **openai** | ≥ 1.40 | Solo si usas otro proveedor con formato OpenAI (OpenAI, Ollama, OpenRouter…) |
| **Gemini** (`GEMINI_MODEL`) | `gemini-3.5-flash-lite` | El LLM: entiende, decide, planifica y transcribe |
| **google-api-python-client** | 2.202.0 | Cliente de la API de Google Calendar v3 |
| **google-auth / google-auth-oauthlib** | 2.63 / 1.5 | Inicio de sesión OAuth con tu cuenta de Google |
| **python-dotenv** | 1.2.4 | Lee las claves del archivo `.env` |
| **zoneinfo** | (incluido en Python) | Zona horaria `America/Bogota` |
| **Git** | — | Control de versiones |

### Arquitectura

```mermaid
flowchart LR
    TG["📱 Telegram<br/>(tu celular)"] <-->|"Bot API<br/>polling"| BOT["🐍 bot.py<br/>(tu PC)"]
    BOT --> LLM["llm.py"] <-->|"API key"| GEM["🧠 Gemini u otro LLM"]
    BOT --> HER["herramientas.py"] --> GCAL["gcal.py"]
    GCAL <-->|"OAuth 2.0"| CAL["📅 Google Calendar API"]
```

### Archivos del proyecto

| Archivo | Qué contiene | ¿Va a git? |
|---------|--------------|------------|
| `bot.py` | Bot de Telegram e instrucciones del agente | ✅ |
| `llm.py` | Conexión con el modelo (Gemini u otro proveedor), ciclo de herramientas y transcripción de voz | ✅ |
| `herramientas.py` | Las 4 herramientas que el LLM puede usar (ver, crear, editar, eliminar) | ✅ |
| `gcal.py` | Conexión y autenticación con Google (Calendar y la hoja de proyectos); ejecútalo para autorizar | ✅ |
| `tareas.py` | Recordatorios sueltos en Google Tasks | ✅ |
| `avisos.py` | Avisos por Telegram a la hora de un recordatorio | ✅ |
| `avisos.json` | Avisos pendientes (se crea solo) | ❌ |
| `planning.py` | Planificación semanal: proyectos en Sheets, horas libres, reparto de bloques | ✅ |
| `proyectos_sheet_id.txt` | ID de tu hoja de proyectos (se crea solo) | ❌ |
| `requirements.txt` | Lista de librerías con su versión | ✅ |
| `docs/` | Esta documentación | ✅ |
| `.env` | Claves: Telegram, tu ID, Gemini, modelo | ❌ **secreto** |
| `credentials.json` | Identidad de tu app en Google Cloud (client id/secret) | ❌ **secreto** |
| `token.json` | Permiso ya concedido a tu Google Calendar (se crea solo) | ❌ **secreto** |
| `Agente_Agenda/` | Entorno virtual (se regenera con `requirements.txt`) | ❌ |

---

## 3. Instalación y configuración paso a paso

### Paso 1 · Descargar el proyecto y preparar el entorno virtual

Necesitas **Python 3.13** (https://www.python.org/downloads/) y **Git**.

```powershell
git clone https://github.com/jhoanduque90-art/Agenda_Agent.git
cd Agenda_Agent
python -m venv Agente_Agenda
Agente_Agenda\Scripts\activate
pip install -r requirements.txt
```

> 💡 Si PowerShell no deja activar el entorno: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
> En macOS o Linux el entorno se activa con `source Agente_Agenda/bin/activate`.

### Paso 2 · Crear el bot en Telegram (espacio 1)

1. En Telegram, abre **@BotFather** → `/newbot`.
2. Ponle nombre y un usuario que termine en `bot`.
3. BotFather te da el **token** → va en `.env` como `TELEGRAM_TOKEN`.

### Paso 3 · Obtener tu ID de usuario de Telegram

El bot solo te responde a ti. Para saber tu ID numérico, escríbele a un bot como **@userinfobot**
→ va en `.env` como `ALLOWED_USER_ID`.

### Paso 4 · Obtener la clave de Gemini (espacio 2)

1. Entra a **Google AI Studio** (https://aistudio.google.com) con tu cuenta de Google.
2. **Get API key → Create API key**.
3. Va en `.env` como `GEMINI_API_KEY`. El modelo se elige con `GEMINI_MODEL`.

> El plan gratis tiene límites de peticiones por minuto y por día. Si se agotan, el bot avisa.

### Paso 5 · Configurar Google Cloud para el Calendario (espacio 3)

Esta es la parte más larga, porque el bot necesita **tu permiso** para tocar tu calendario.

1. Entra a **Google Cloud Console** (https://console.cloud.google.com) y crea un **proyecto nuevo**.
2. **APIs y servicios → Biblioteca** → busca **Google Calendar API** → **Habilitar**. Haz lo mismo con
   **Google Sheets API** (hoja de proyectos) y **Google Tasks API** (recordatorios sueltos).
   ⚠️ Hazlo en el **mismo proyecto** al que pertenece tu `credentials.json` (su `project_id`), no en el
   "Default Gemini Project" que crea AI Studio: Google revisa las APIs del proyecto dueño de las credenciales.
3. Configura la **pantalla de consentimiento de OAuth** (en la consola nueva se llama
   *Google Auth Platform*):
   - Tipo de usuario: **Externo**.
   - Nombre de la app y tu correo.
   - En **Público / Usuarios de prueba**, agrega **tu propio correo de Gmail**.
4. **Credenciales / Clientes → Crear cliente OAuth** → tipo **App de escritorio**.
5. **Descarga el JSON**, renómbralo `credentials.json` y ponlo en la carpeta del proyecto.

> ⚠️ Mientras la app esté en modo **"Prueba"**, Google vence el permiso (refresh token) a los
> **7 días**: tendrás que borrar `token.json` y autorizar de nuevo. Para evitarlo, pasa la app a
> **En producción** en la pantalla de consentimiento (seguirá saliendo el aviso de app no verificada).

### Paso 6 · Crear el archivo `.env`

```env
TELEGRAM_TOKEN=el_token_de_botfather
ALLOWED_USER_ID=tu_id_numerico
GEMINI_API_KEY=tu_clave_de_ai_studio
GEMINI_MODEL=gemini-3.5-flash-lite
```

> Para usar otro modelo, ver la sección **"Cambiar de modelo o proveedor"** más abajo.

### Paso 7 · Primera autorización con Google

```powershell
python gcal.py
```

- Se abre el navegador → eliges tu cuenta → aceptas los permisos de **Calendar**, **Tasks** y
  **archivos de Drive creados por esta app** (aparece un aviso de "app no verificada": es normal porque la app es tuya; continúa).
- Se crea `token.json`, el calendario **"Plan IA"** y la hoja **"Agenda Bot - Proyectos"** en tu Google Drive.
  El programa imprime el enlace de la hoja.

> Si ya tenías el bot funcionando antes, tu `token.json` puede no tener los permisos nuevos (hoja de
> proyectos o tareas): borra `token.json` y vuelve a ejecutar `python gcal.py`. Si no lo haces, el bot te avisará.

### Paso 8 · Encender el bot

```powershell
Agente_Agenda\Scripts\activate
python bot.py
```

Debe aparecer `Bot corriendo...`. El bot funciona **mientras esta ventana esté abierta y el PC encendido**.

### Paso 9 · Proteger los secretos

El `.gitignore` del proyecto ya excluye `.env`, `token.json`, `credentials.json`, el entorno virtual
y `__pycache__/`. **Nunca subas esos archivos a un repositorio**, y menos si es público.
Antes de cada commit revisa con `git status` que no aparezca ninguno.

---

## 4. Cómo usarlo

| Quieres… | Escríbele o dile por voz… |
|----------|---------------------------|
| Planear el día | "Organízame mañana: 2 horas de estudio, gimnasio y llamar a mi mamá" |
| Planear la semana | "Planea mi semana" · "Agrega el proyecto Tesis con prioridad alta…" · "¿Cómo voy?" |
| Agendar algo puntual | "El viernes a las 4 tengo cita médica, avísame 30 minutos antes" |
| Reunión con invitados | "Agéndame una reunión el lunes a las 10 con ana@gmail.com y luis@empresa.com" |
| Invitar a alguien más | "Agrega a pedro@gmail.com a la reunión del lunes" |
| Añadir Meet a un evento | "Ponle Meet a la reunión del jueves" |
| Ver tu agenda | "¿Qué tengo el jueves?" |
| Mover un evento | "Pasa la reunión de mañana a las 5" |
| Borrar un evento | "Cancela el gimnasio del sábado" |
| Colores | "Ponle colores" (usa la guía de categorías del prompt) |
| Empezar de cero | `/nuevo` (borra la memoria de la conversación) |

**Conversación nueva automática:** si pasan más de **30 minutos** sin escribirle, el bot empieza una
conversación nueva y te avisa con 🔄. Así el historial no crece sin límite y cada mensaje gasta menos
tokens. Lo que ya agendaste no se pierde (está en Google Calendar); solo hay que repetir una propuesta
que hubiera quedado pendiente. Se cambia en `.env` con `INACTIVIDAD_MIN=45` (o `0` para desactivarlo).

**Reglas que sigue:** cuando busca un hueco usa tu horario habitual (8:00 a 20:00, almuerzo de 12:30 a 13:30);
si le das una hora concreta fuera de ese rango, la respeta. Nunca agenda sin tu "sí"
y avisa si un evento es de tu calendario **Principal**.

**Reuniones con invitados:** se crean en tu calendario **Principal** con un enlace de **Google Meet**,
y cada invitado recibe un correo de Google Calendar con ese enlace. El bot también te lo envía por Telegram. Si mueves o cancelas la reunión, también les llega el aviso. Por voz, di el correo
despacio ("ana arroba gmail punto com") y revisa la lista que te muestra el bot antes de decir "sí":
una invitación enviada ya no se puede retirar.

---

### Planificación semanal por proyectos

1. **Registra tus proyectos.** Escríbele, por ejemplo: *"Agrega el proyecto Tesis: prioridad alta, entrega
   el 31 de enero, me faltan unas 40 horas, máximo 10 horas por semana, prefiero las mañanas en bloques
   de 2 horas"*. También puedes llenar la hoja **"Agenda Bot - Proyectos"** a mano:

   | Columna | Qué poner |
   |---------|-----------|
   | Proyecto | Nombre |
   | Prioridad | alta, media o baja |
   | Fecha límite | AAAA-MM-DD (opcional) |
   | Horas restantes | Horas de trabajo que faltan (opcional) |
   | Máx horas/semana | Tope semanal (opcional) |
   | Preferencia | mañana, tarde o cualquiera |
   | Bloque (min) | Duración de cada bloque, de 30 a 240 |
   | Color | Color de los bloques en el calendario |
   | Activo | sí / no (para pausar un proyecto) |
   | Notas | Libre |

2. **Pide el plan:** *"Planea mi semana"*. El bot calcula tus horas libres, te recomienda horas por
   proyecto y te explica por qué. Ajusta lo que quieras (*"baja la tesis a 6"*).
3. **Revisa los bloques** que te propone, agrupados por día, y di **"sí"** para crearlos en "Plan IA".
4. **Revisa tu avance:** *"¿Cómo voy esta semana?"*.

Cómo calcula la sugerencia: horas restantes ÷ semanas hasta la fecha límite, con el tope semanal.
Si no hay datos, usa la prioridad (alta 6 h, media 4 h, baja 2 h).

El horario de planificación se configura en `.env` (opcional):

```env
PLAN_DIAS=0,1,2,3,4,5        # 0 = lunes ... 6 = domingo
PLAN_INICIO=08:00
PLAN_FIN=20:00
PLAN_ALMUERZO=12:30-13:30
```

### Recordatorios sueltos (Google Tasks)

Para cosas por hacer que no necesitan un bloque de tiempo:

| Quieres… | Dile… |
|----------|-------|
| Crear un recordatorio | "Recuérdame llamar a Juan mañana" · "Tengo que escribirle a la profe el viernes" |
| Ver pendientes | "¿Qué tengo pendiente?" · "¿Qué tareas tengo esta semana?" |
| Marcar como hecho | "Ya llamé a Juan" |
| Borrar | "Borra la tarea de comprar el regalo" (te pide confirmación) |

Las tareas quedan en **Mis tareas** de Google y se ven en Google Calendar y en la app **Google Tasks**.

**Avisos a la hora exacta:** Google Tasks no guarda la hora por la API. Si das una hora
("recuérdame llamar a Juan mañana a las 10"), la tarea aparece como "Llamar a Juan (10:00)" y además
**el bot te escribe por Telegram a esa hora**: "⏰ Recordatorio: Llamar a Juan (10:00)".
- El aviso llega mientras el bot esté encendido; si estaba apagado, llega al encenderlo, marcado como atrasado.
- Si marcas la tarea como hecha antes, no te avisa. Completarla o borrarla desde el bot cancela el aviso.
- Los avisos se guardan en `avisos.json` (local, no se sube a git).

### Cambiar tu horario habitual

El horario está escrito en el prompt, en `bot.py` (variable `INSTRUCCIONES`, regla "Mi horario habitual…").
Edítalo ahí, reinicia el bot y actualiza la copia en `prompts/`. Escribe las reglas pensando en sus
excepciones: un modelo que obedece mucho el prompt (como Nemotron) aplicará al pie de la letra una regla
como "no agendes fuera de ese rango", aunque le insistas.

## 5. Cambiar de modelo o proveedor

Todo se hace en `.env`; después reinicia el bot. Al arrancar muestra
`Bot corriendo... (proveedor: …, modelo: …)` para que confirmes cuál está usando.

| Quieres usar… | Agrega al `.env` |
|---------------|------------------|
| Otro modelo de Gemini | `GEMINI_MODEL=nombre-del-modelo` |
| OpenAI | `LLM_PROVEEDOR=openai` · `LLM_MODELO=<modelo>` · `LLM_API_KEY=<clave de OpenAI>` |
| Un modelo local con Ollama | `LLM_PROVEEDOR=ollama` · `LLM_MODELO=<modelo descargado, p. ej. qwen3>` (sin clave) |
| Muchos modelos con una clave | `LLM_PROVEEDOR=openrouter` · `LLM_MODELO=<proveedor/modelo>` · `LLM_API_KEY=<clave de OpenRouter>` |
| Otro servicio con formato OpenAI | `LLM_PROVEEDOR=otro` · `LLM_BASE_URL=<dirección>` · `LLM_MODELO=…` · `LLM_API_KEY=…` |

- Para cualquier proveedor que no sea `gemini` instala la librería: `pip install openai`.
- Con **Ollama**, instálalo desde https://ollama.com, descarga un modelo (`ollama pull <modelo>`) y
  déjalo abierto. Elige un modelo que soporte herramientas (*tools*).
- Las **notas de voz** se siguen transcribiendo con Gemini: conserva `GEMINI_API_KEY`.
- Cada vez que cambies de modelo, corre los [casos de prueba](evals/casos_de_prueba.md): no todos
  los modelos respetan igual la regla de pedir confirmación.
- Los nombres de los modelos cambian seguido: consulta la página de cada proveedor.

## 6. Problemas comunes

| Síntoma | Causa probable | Solución |
|---------|----------------|----------|
| El bot no responde nada | No está corriendo, o escribes desde otra cuenta | Revisa la ventana de `python bot.py` y `ALLOWED_USER_ID` |
| "Se agotó la cuota…" | Límite gratis de Gemini | Espera o cambia `GEMINI_MODEL` |
| "El modelo de IA no respondió…" | Cualquier error del modelo (red, clave, nombre del modelo, saturación) | Mira el `ERROR:` que imprime la consola |
| "Falta autorizar Google o el permiso venció" | `token.json` sin el permiso de la hoja, vencido o revocado | Detén el bot, borra `token.json` y ejecuta `python gcal.py` |
| `Flood control exceeded` / "Telegram pidió esperar" | El bot envió muchos mensajes seguidos y Telegram lo frenó | Nada: el bot espera y reintenta solo. Evita enviar varios mensajes mientras responde |
| `Bad Gateway` / "Aviso de red con Telegram" | Falla pasajera de los servidores de Telegram o de tu red | Nada: se reintenta solo. Si dura varios minutos, revisa tu conexión |
| "…API has not been used in project… or it is disabled" | La API (Sheets o Tasks) no está habilitada en el proyecto de tu `credentials.json` | Habilítala en ese proyecto (revisa el `project_id`), espera 1-2 minutos y reintenta |
| "No encuentro ese plan" | El bot se reinició entre la propuesta y el "sí" | Pide el plan de nuevo |
| `No module named 'openai'` | Usas otro proveedor sin la librería | `pip install openai` |
| `Connection refused` con Ollama | Ollama no está abierto | Abre Ollama y revisa `ollama list` |
| Se queda pensando para siempre al usar el calendario | `token.json` vencido: intenta abrir el navegador | Detén el bot, borra `token.json`, ejecuta `python gcal.py` |
| `invalid_grant` | Permiso de Google vencido o revocado | Igual que arriba |
| No encuentra `credentials.json` | Iniciaste el bot desde otra carpeta | Ejecuta siempre desde la carpeta del proyecto |

---

## 7. Si se filtra una clave

| Secreto | Cómo revocarlo |
|---------|----------------|
| `TELEGRAM_TOKEN` | @BotFather → `/revoke` |
| `GEMINI_API_KEY` | AI Studio → eliminar la clave y crear otra |
| `LLM_API_KEY` | Panel del proveedor (OpenAI, OpenRouter…) → revocar y crear otra |
| `credentials.json` | Google Cloud → Credenciales → eliminar el cliente OAuth y crear otro |
| `token.json` | https://myaccount.google.com/permissions → quitar el acceso a la app |
