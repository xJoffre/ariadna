+++
title = "Particionar appointment_events por mes antes del pago al reservar"
labels = ["deuda-tecnica"]
state = "open"
+++

`appointment_events` guarda cada cambio de estado de una cita. Tiene unos 180 millones de filas y crece unos 9 millones al mes. El pago al reservar añadirá eventos nuevos (`payment_started`, `payment_expired`, `deposit_refunded`) y las consultas del historial de una cita ya pasan de un segundo en las clínicas grandes.

**Plan**, siguiendo la pauta de migraciones-sin-parada:

1. Crear `appointment_events_p`, particionada por rango mensual sobre `created_at`.
2. Escribir en las dos tablas.
3. Copiar el histórico por lotes con `backfill_column`, de noche, vigilando el retraso de la réplica.
4. Leer de la nueva.
5. Una semana después, renombrar y borrar la vieja.

Una tarea de beat, `create_event_partitions`, creará las particiones con 3 meses de adelanto. Las de más de 3 años se podrán separar y archivar en lugar de borrar fila a fila.

Responsable: Pablo Herrero. Tiene que estar terminado antes de que empiece el piloto del pago al reservar.
