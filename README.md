# Agenda Bot 📅🤖

Asistente personal de agenda por **Telegram**. Entiende texto y notas de voz con **Gemini**,
consulta tu **Google Calendar**, te propone un plan y lo agenda cuando lo confirmas.

> Proyecto de aprendizaje sobre **agentes de IA**: uso de herramientas (Tool Use), planificación
> y humano en el ciclo.

## ¿Qué puede hacer?

- 🗓️ Planear tu día respetando tu horario y los eventos que ya tienes.
- 🎤 Entender notas de voz.
- ✏️ Crear, mover y eliminar eventos, siempre pidiendo confirmación antes.
- 👥 Agendar reuniones virtuales con **Google Meet** e invitar personas por su correo (Google les envía la invitación con el enlace).
- ✅ Crear recordatorios sueltos en Google Tasks ("recuérdame llamar a Juan mañana a las 10"), con aviso por Telegram a la hora exacta.
- 📊 Planear tu semana por proyectos: recomienda horas según prioridad y fecha límite, busca los huecos y agenda los bloques.
- 🎨 Poner colores por categoría y recordatorios.

```
Tú:   Mañana quiero ir al gimnasio una hora en la tarde
Bot:  Propongo 17:00-18:00: Gimnasio. ¿Lo agendo?
Tú:   sí
Bot:  Listo: Gimnasio mañana 17:00-18:00.
```

## Inicio rápido

```powershell
git clone https://github.com/jhoanduque90-art/Agenda_Agent.git
cd Agenda_Agent
python -m venv Agente_Agenda
Agente_Agenda\Scripts\activate
pip install -r requirements.txt
# crea .env y credentials.json (ver el manual)
python gcal.py   # primera autorización con Google
python bot.py
```

La configuración completa (Telegram, Gemini y Google Cloud) está en el
**[Manual de usuario](docs/02_MANUAL_DE_USUARIO.md)**.

## Documentación

| Documento | Para qué |
|-----------|----------|
| [Ficha del agente](docs/00_FICHA_DEL_AGENTE.md) | Resumen en media página: objetivo, capacidades, límites |
| [Flujo agéntico](docs/01_FLUJO_AGENTICO.md) | Diagramas: dónde usa el LLM, dónde usa herramientas, patrones |
| [Manual de usuario](docs/02_MANUAL_DE_USUARIO.md) | Instalación, configuración y uso |
| [Herramientas](docs/04_HERRAMIENTAS.md) | Contrato de cada herramienta que usa el agente |
| [Riesgos y permisos](docs/05_RIESGOS_Y_PERMISOS.md) | Qué puede tocar el agente y cómo se controla |
| [Decisiones (ADR)](docs/decisiones/) | Por qué se eligió cada tecnología o diseño |
| [Casos de prueba](docs/evals/casos_de_prueba.md) | Cómo debe comportarse el agente ante cada situación |
| [Prompt del agente](prompts/agenda_v7.md) | Instrucciones del sistema, versionadas |
| [CHANGELOG](CHANGELOG.md) | Historial de cambios |

## Tecnologías

Python 3.13 · python-telegram-bot · google-genai (Gemini) · openai (opcional, otros proveedores) · Google Calendar API · OAuth 2.0 · python-dotenv

El modelo se puede cambiar en `.env`: Gemini, OpenAI, Ollama (local), OpenRouter u otro servicio con formato OpenAI.

## Seguridad

`.env`, `credentials.json` y `token.json` contienen claves y **nunca** deben subirse al repositorio
(ya están en `.gitignore`).
