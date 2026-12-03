# 01 · Flujo agéntico de Agenda Bot

> Cómo piensa y actúa el agente: qué pasos sigue, dónde usa un **LLM**, dónde usa **herramientas (tools)**
> y qué **patrones agénticos** aplica.
> Los diagramas están en Mermaid: se ven como dibujo en GitHub, en VS Code (extensión
> *Markdown Preview Mermaid Support*) o pegándolos en https://mermaid.live

---

## 1. Vista general en una frase

Un usuario le habla por **Telegram** (texto o voz). **Gemini** (el LLM) entiende la petición y decide
si necesita consultar o cambiar tu **Google Calendar** a través de 4 herramientas. Antes de crear,
editar o borrar algo, **te pide confirmación** (humano en el ciclo).

---

## 2. Diagrama del flujo paso a paso

Leyenda: 🧠 = LLM · 🔧 = herramienta/API · 👤 = humano · ⚙️ = código propio (Python, sin IA)

```mermaid
flowchart TD
    U(["👤 Usuario en Telegram"])

    U -->|"mensaje de texto"| A1
    U -->|"nota de voz"| A1

    A1{"⚙️ ¿El remitente es<br/>ALLOWED_USER_ID?"}
    A1 -->|"no"| X(["Se ignora en silencio"])
    A1 -->|"sí, es voz"| V1["🔧 Telegram API<br/>descarga el audio .ogg"]
    A1 -->|"sí, es texto"| P1

    V1 --> V2["🧠 Gemini<br/>transcribe el audio a texto"]
    V2 --> V3["⚙️ Responde: 🎤 Entendí: ..."]
    V3 --> P1

    P1["⚙️ Agrega la marca de tiempo<br/>[Ahora: martes 2026-12-01 22:44]"]
    P1 --> I1{"⚙️ ¿Más de 30 min<br/>desde el último mensaje?"}
    I1 -->|"sí"| I2["⚙️ Conversación nueva<br/>(historial vacío) y avisa 🔄"]
    I1 -->|"no"| L1
    I2 --> L1

    subgraph CICLO ["Ciclo de razonamiento + herramientas (máx. 10 llamadas por mensaje)"]
        L1["🧠 Gemini razona con:<br/>instrucciones del sistema +<br/>historial + tu mensaje"]
        L1 --> D1{"🧠 ¿Necesito<br/>una herramienta?"}
        D1 -->|"sí"| T0{"¿Cuál?"}
        T0 --> T1["🔧 ver_eventos<br/>consulta Principal + Plan IA"]
        T0 --> T2["🔧 crear_evento_plan"]
        T0 --> T3["🔧 editar_evento"]
        T0 --> T4["🔧 eliminar_evento"]
        T1 --> G[("🔧 Google Calendar API")]
        T2 --> G
        T3 --> G
        T4 --> G
        G -->|"resultado en JSON / texto"| L1
    end

    D1 -->|"no"| R1["🧠 Redacta la respuesta:<br/>plan propuesto, pregunta o resumen"]
    R1 --> R2["⚙️ Telegram envía la respuesta"]
    R2 --> U

    U -.->|"👤 'sí, agéndalo'<br/>(confirmación)"| A1

    classDef llm fill:#e8dcff,stroke:#7a4fd6,color:#222
    classDef tool fill:#d8f0e0,stroke:#2e8b57,color:#222
    classDef human fill:#ffe9c7,stroke:#d9822b,color:#222
    classDef code fill:#e6eef7,stroke:#5b7fa6,color:#222
    class V2,L1,D1,R1 llm
    class V1,T1,T2,T3,T4,G tool
    class U,X human
    class A1,V3,P1,R2,T0,I1,I2 code
```

### Los pasos explicados

| # | Paso | Quién lo hace | Archivo |
|---|------|---------------|---------|
| 1 | Recibir el mensaje (texto o voz) | 🔧 Telegram API (`python-telegram-bot`) | `bot.py` |
| 2 | Verificar que eres tú (`ALLOWED_USER_ID`) | ⚙️ Código | `bot.py` → `texto()`, `voz()` |
| 3 | Si es voz: descargar y transcribir | 🔧 Telegram + 🧠 Gemini (multimodal) | `bot.py` → `transcribir()` |
| 4 | Añadir fecha y hora actual al mensaje | ⚙️ Código | `bot.py` → `atender()` |
| 4b | Si pasaron más de 30 min sin mensajes, empezar conversación nueva | ⚙️ Código | `bot.py` → `conversacion_actual()` |
| 5 | Entender la intención y decidir qué hacer | 🧠 Gemini | `INSTRUCCIONES` en `bot.py` |
| 6 | Consultar / crear / editar / eliminar eventos | 🔧 Herramientas → Google Calendar | `herramientas.py`, `gcal.py` |
| 7 | Leer el resultado de la herramienta y seguir razonando | 🧠 LLM (ciclo de herramientas) | `llm.py` |
| 8 | Responder: plan, pregunta o confirmación de lo hecho | 🧠 Gemini → 🔧 Telegram | `bot.py` |
| 9 | Esperar tu "sí" antes de cambiar el calendario | 👤 Tú | Regla en `INSTRUCCIONES` |

> **El ciclo de herramientas (pasos 5 a 7)** vive en `llm.py` y depende del proveedor (`LLM_PROVEEDOR`):
> - **`gemini`** (por defecto): la librería `google-genai` lo ejecuta sola (*Automatic Function Calling*).
> - **Formato OpenAI** (`openai`, `ollama`, `openrouter`…): está escrito a mano en
>   `_ConversacionOpenAI.enviar()`. Es la forma más clara de ver cómo funciona un agente por dentro:
>
> ```python
> for _ in range(10):
>     respuesta = modelo(historial, herramientas)       # 1. el LLM razona
>     if not respuesta.pide_herramientas:
>         return respuesta.texto                         # 2. respuesta final
>     historial += respuesta.pedidos                     # 3. guarda qué pidió
>     for pedido in respuesta.pedidos:
>         historial += ejecutar(pedido)                  #    ejecuta y devuelve el resultado
> ```                                                    # 4. y vuelve a empezar

---

## 3. Ejemplo real de una conversación (diagrama de secuencia)

Petición: *"Mañana quiero ir al gimnasio una hora en la tarde"*

```mermaid
sequenceDiagram
    autonumber
    actor U as 👤 Tú
    participant B as ⚙️ bot.py
    participant L as 🧠 Gemini
    participant H as 🔧 herramientas.py
    participant C as 🔧 Google Calendar

    U->>B: "Mañana quiero ir al gimnasio una hora en la tarde"
    B->>L: [Ahora: martes 2026-12-01 22:44] + mensaje
    L->>H: ver_eventos(2026-12-02T00:00, 2026-12-02T23:59)
    H->>C: events.list (Principal y Plan IA)
    C-->>H: eventos del día
    H-->>L: JSON con los eventos
    Note over L: Planifica: busca un hueco libre<br/>entre 8:00 y 20:00, fuera del almuerzo
    L-->>B: "Propongo 17:00-18:00: Gimnasio (mandarina). ¿Lo agendo?"
    B-->>U: propuesta
    U->>B: "sí, dale"
    B->>L: [Ahora: ...] + "sí, dale"
    L->>H: crear_evento_plan("Gimnasio", 17:00, 18:00)
    H->>C: events.insert (calendario Plan IA)
    C-->>H: evento creado
    H-->>L: "Evento creado: Gimnasio (...)"
    L-->>B: "Listo: Gimnasio mañana 17:00-18:00."
    B-->>U: confirmación
```

---

## 4. Bloques de construcción (building blocks) usados

Basado en la tabla *"What building blocks do you have?"*:

| Bloque | Tipo | ¿Se usa? | Dónde en Agenda Bot |
|--------|------|----------|---------------------|
| **Modelos** | LLM | ✅ | Gemini por defecto, intercambiable en `.env` (`LLM_PROVEEDOR`, `LLM_MODELO`): entiende, decide, planifica y redacta |
| | Otros modelos de IA | ✅ (con el mismo LLM) | Voz → texto: Gemini es multimodal y transcribe el audio. No hay un modelo de voz aparte (como Whisper) |
| **Herramientas** | API | ✅ | Google Calendar API (consultar/crear/editar/borrar) y Telegram Bot API (recibir/enviar mensajes) |
| | Recuperación de información | 🟡 parcial | `ver_eventos` recupera datos en vivo del calendario. **No** hay base de datos ni RAG |
| | Ejecución de código | ❌ | El agente no ejecuta código; las fechas las calcula el LLM mentalmente |

---

## 5. Patrones agénticos

| Patrón | ¿Lo aplica? | Cómo se ve en este agente |
|--------|-------------|---------------------------|
| **Tool Use** (uso de herramientas) | ✅ **Sí, es el patrón principal** | El LLM decide por sí mismo cuándo llamar `ver_eventos`, `crear_evento_plan`, `editar_evento` o `eliminar_evento`. Las herramientas son funciones de Python con *docstrings*: la librería las convierte en la descripción que lee el LLM |
| **Planning** (planificación) | 🟡 **Parcial** | El LLM arma un plan de bloques horarios ("hora inicio – hora fin: actividad") y decide la secuencia de herramientas (primero `ver_eventos`, luego crear). Pero no hay un paso de planificación separado ni explícito: todo ocurre dentro de una sola llamada |
| **Reflection** (reflexión / autocrítica) | ❌ **No** (lo reemplaza el humano) | El agente no revisa su propio plan antes de mostrarlo. La revisión la haces **tú** al confirmar: es *human-in-the-loop*. La regla "consulta el calendario antes de proponer" es una validación con datos, no una reflexión |
| **Multi-agent** (varios agentes) | ❌ **No** | Hay un solo agente con un solo prompt. La transcripción la hace el mismo modelo con otra instrucción, pero no es un agente que razone por su cuenta |

### Nivel de autonomía

**Semi-autónomo con humano en el ciclo.** El agente decide **qué** consultar sin preguntar, pero
para **cambiar** el calendario necesita tu confirmación. Ojo: esa confirmación la exige el **prompt**,
no el código.

```mermaid
flowchart LR
    A["Solo responde<br/>(chatbot)"] --> B["Consulta datos<br/>por su cuenta"] --> C["Propone acciones<br/>y pide permiso"] --> D["Actúa solo<br/>sin preguntar"]
    style C fill:#7a4fd6,color:#fff,stroke:#7a4fd6
```
*Agenda Bot está en el nivel resaltado.*
