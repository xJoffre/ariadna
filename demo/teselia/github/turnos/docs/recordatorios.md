# Recordatorios

Los recordatorios son la funcionalidad más usada de Turnos: en 2026 salen de media 1,8 millones al mes entre correo (Amazon SES) y SMS. Producto: Elena Roca. Código: `apps/reminders`.

## Cuándo salen

- Por defecto, 24 horas antes de la cita. Cada clínica elige entre 2 y 72 horas y puede añadir un segundo recordatorio.
- La hora se calcula con la zona horaria de la sede (`Europe/Madrid`, `Atlantic/Canary` o `Europe/Lisbon`), nunca con la del servidor, que está en UTC.
- Ningún SMS sale entre las 22:00 y las 8:00 hora de la sede. Si el envío cae en esa franja, se adelanta a las 21:30 de la víspera. El correo no tiene esta restricción.

## Cómo funciona la cola

1. Celery beat lanza `schedule_due_reminders` cada 5 minutos. Busca las citas cuyo recordatorio toca en los 5 minutos siguientes y encola una tarea `send_reminder` por cita y canal.
2. Los envíos van a la cola `recordatorios`, con workers que no comparten capacidad con `informes` ni con `default`.
3. Antes de llamar al proveedor, `send_reminder` reserva el envío en la tabla `reminder_sends`. Si la reserva ya existe, termina sin hacer nada. Es la protección que se añadió tras INC-2026-09 ([ADR 0004](adr/0004-idempotencia-envios-recordatorios.md)).
4. Las tareas usan `acks_late`: si un worker muere o pierde Redis a mitad de envío, la tarea vuelve a la cola y la reserva impide el duplicado. Por eso reencolar es seguro y purgar la cola no lo es nunca.

## Reintentos

Solo se reintentan los errores temporales: tiempos de espera agotados y respuestas 5xx o 429 del proveedor. Como máximo 4 reintentos, con espera exponencial a partir de 60 segundos y algo de aleatoriedad para no golpear al proveedor todos a la vez. Un número mal formado o que el proveedor rechaza por no ser un móvil no se reintenta: el envío queda como fallido con su motivo.

## Proveedores de SMS

Mensajia es el principal y Altavoz SMS el respaldo. Desde agosto de 2026 la conmutación es automática y por país ([ADR 0003](adr/0003-conmutacion-automatica-sms.md)): si la tasa de entrega de España o de Portugal cae por debajo del 85 % durante 10 minutos, ese país pasa a Altavoz SMS. La tasa cuenta tanto los errores de envío como los mensajes sin acuse de entrega. La vuelta a Mensajia es manual. Qué hacer cuando salta: runbook `sms-proveedor-caido.md` del repo `infraestructura`.

Limitación conocida: como se mide por país, un fallo que afecta a un solo operador no llega al umbral. Hay un issue abierto para medir también por operador.

## WhatsApp

Llega en el primer trimestre de 2027 con Meta Cloud API, detrás del flag `recordatorios_whatsapp` ([ADR 0005](adr/0005-whatsapp-meta-cloud-api.md)). Reutiliza la reserva de envíos y la política de reintentos de este documento.
