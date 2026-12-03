# ADR-005 · OAuth de aplicación de escritorio con token.json local

- **Fecha:** 2026-12-01
- **Estado:** Aceptada

## Contexto
El bot necesita acceder al Google Calendar personal del usuario, no a uno compartido ni de empresa.

## Decisión
Cliente **OAuth tipo "App de escritorio"** (`credentials.json`). La primera vez el usuario autoriza
en el navegador y el permiso se guarda en `token.json`, que se renueva solo.

## Alternativas consideradas
| Opción | A favor | En contra |
|--------|---------|-----------|
| OAuth escritorio (elegida) | Accede a tu calendario personal; configuración estándar | Primera autorización manual; en modo "Prueba" el permiso vence a los 7 días |
| Cuenta de servicio | No vence ni pide navegador | No ve tu calendario personal salvo que lo compartas con ella |
| API key | Simple | No sirve para datos privados |

## Consecuencias
- ✅ Acceso a tu calendario sin compartirlo con nadie.
- ⚠️ `token.json` equivale a una contraseña: nunca va a git.
- ⚠️ El alcance `auth/calendar` da acceso a **todos** los calendarios de la cuenta.
- 🔁 Pasar la app a "En producción" para que el permiso no venza cada semana.
