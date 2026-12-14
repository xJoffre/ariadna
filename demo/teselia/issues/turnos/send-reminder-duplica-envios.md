+++
title = "send_reminder envía dos veces si Celery vuelve a entregar la tarea"
labels = ["bug", "recordatorios"]
state = "closed"
+++

Abierto tras INC-2026-09 (23 de septiembre): 1.200 pacientes recibieron el mismo recordatorio repetido.

`send_reminder` llama al proveedor sin comprobar antes si ese recordatorio ya salió. Como las tareas usan `acks_late`, cualquier corte entre la llamada al proveedor y la confirmación a Redis hace que Celery entregue la tarea otra vez, y el paciente recibe un segundo mensaje.

**Para reproducirlo en local:**
1. `make up` y una cita con recordatorio pendiente.
2. Encolar `send_reminder` para esa cita.
3. Justo cuando aparezca la línea `[sms-sandbox]` en el log, `docker compose kill worker`, y volver a arrancarlo.
4. Aparece una segunda línea `[sms-sandbox]` para la misma cita.

**Esperado:** un único envío por cita, canal y tipo de recordatorio, pase lo que pase con el worker.

---

Javier Ortega añadió la reserva del envío en `reminder_sends`, con restricción única por cita, canal y tipo de recordatorio, y una prueba que ejecuta la tarea dos veces seguidas. El diseño está en el ADR 0004. Desplegado el 9 de octubre por la mañana. Cerrado.
