# ADR-002 · Telegram como interfaz, en modo polling

- **Fecha:** 2026-12-01
- **Estado:** Aceptada

## Contexto
Se necesitaba hablar con el agente desde el celular, por texto y por voz, sin construir una app.

## Decisión
Usar un **bot de Telegram** con `python-telegram-bot` en modo **polling** (el bot pregunta a
Telegram si hay mensajes nuevos), ejecutándose en un computador personal.

## Alternativas consideradas
| Opción | A favor | En contra |
|--------|---------|-----------|
| Telegram (elegida) | API gratuita, bots fáciles de crear con @BotFather, notas de voz incluidas | Requiere tener Telegram |
| WhatsApp | Más usado | API oficial de pago y con verificación de negocio |
| App web propia | Control total | Mucho más trabajo; la voz hay que implementarla |
| Webhook en vez de polling | Más eficiente | Requiere servidor público con HTTPS |

## Consecuencias
- ✅ Sin servidor ni dominio: funciona desde cualquier PC con internet.
- ⚠️ El bot solo responde mientras el proceso esté corriendo.
- 🔁 Para tenerlo siempre disponible: servicio de Windows, servidor en la nube y quizá webhook.
