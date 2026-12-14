+++
title = "Alerta si un paciente recibe dos recordatorios de la misma cita en 24 horas"
labels = ["mejora", "recordatorios"]
state = "closed"
+++

Acción de INC-2026-09. Aquel día los primeros avisos fueron tickets de clínicas, 15 minutos después de que empezaran los duplicados. La reserva de envíos ya impide repetir un mismo recordatorio, pero queremos una red de seguridad por si un fallo distinto vuelve a duplicar, por ejemplo uno que mande el primero y el segundo recordatorio casi a la vez.

Propuesta:

- Una tarea cada 10 minutos que cuente las citas con más de un envío `sent` por el mismo canal en las últimas 24 horas, sin contar los segundos recordatorios configurados por la clínica.
- Publicar el número como métrica `RecordatoriosRepetidos` en `Turnos/App`.
- Alarma p2 si pasa de 20 en una ventana de 10 minutos.

— Pablo

**Hecho el 16 de octubre.** La tarea es `detect_duplicate_reminders`, la métrica se ve en el panel `turnos-sms` y la alarma se creó con el módulo de alarmas del repo `infraestructura`. Desde entonces en producción no ha saltado ninguna vez; solo lo hizo en staging, en una prueba provocada. Cerrado.
