# ADR 0004: Idempotencia en el envío de recordatorios

- Fecha: 29 de septiembre de 2026.
- Autor: Javier Ortega. Revisan: Pablo Herrero y Elena Roca.
- Estado: aceptada. En producción desde el 9 de octubre de 2026.

## Contexto

En INC-2026-09 una conmutación del nodo de Redis hizo que Celery volviera a entregar tareas de envío que ya se habían ejecutado, y 1.200 pacientes recibieron el mismo recordatorio repetido. Celery entrega cada tarea al menos una vez ([ADR 0002](0002-celery-redis-tareas-segundo-plano.md)), así que cualquier tarea con efectos fuera de Turnos tiene que tolerar ejecutarse dos veces.

## Opciones

- **Cerrojo en Redis (`SET NX`) por cita y canal.** Descartada: el componente que falló fue Redis y no podía ser también la protección.
- **Que el proveedor descarte los duplicados.** Mensajia acepta una referencia nuestra en cada envío, pero no la usa para deduplicar, y Altavoz SMS ni siquiera la acepta.
- **Registro en PostgreSQL con restricción única.** Elegida. Es el mismo patrón que ya usamos con los eventos de Stripe en `stripe_events`.

## Decisión

La tabla `reminder_sends` tiene una restricción única sobre `(appointment_id, channel, reminder_kind)`, donde `reminder_kind` es `first` o `second`. Antes de llamar al proveedor, `send_reminder` hace `INSERT ... ON CONFLICT DO NOTHING` con estado `reserved`. Si no inserta nada, otra ejecución ya tiene el envío y la tarea termina. Después de la llamada, el estado pasa a `sent` o `failed`.

Los reintentos por error temporal no chocan con la reserva. Antes de reintentar, la tarea deja la fila en `retrying`; la siguiente ejecución solo llama al proveedor si consigue pasarla a `reserved` con un `UPDATE ... WHERE state = 'retrying'`. Una entrega repetida de Celery encuentra `reserved` y se detiene.

Si una fila sigue en `reserved` 15 minutos después, no se reenvía: pasa a `unknown` y la tarea nocturna `reconcile_reminder_sends` la cruza con el informe de envíos del proveedor. Preferimos perder un recordatorio a mandarlo dos veces.

## Consecuencias

- Una escritura más por envío. Las filas de más de 13 meses se borran cada noche.
- Toda tarea de Celery con efectos externos sigue este patrón y tiene una prueba que la ejecuta dos veces (ver [estrategia de tests](../estrategia-tests.md)).
- El canal de WhatsApp reutiliza la misma tabla y el mismo mecanismo.
