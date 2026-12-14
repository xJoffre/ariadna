+++
title = "Fisioterapia Benimaclet: los pacientes reciben el recordatorio dos veces"
labels = ["escalado", "n3", "sms"]
state = "closed"
+++

**Clínica:** Fisioterapia Benimaclet (Valencia), plan Clínica. Ticket de Zendesk #47720.

El 23 de septiembre la clínica nos avisa de que 14 pacientes con cita el día 24 han recibido el mismo SMS de recordatorio dos veces, uno a las 10:02 y otro a las 10:09. En **Envíos** aparecen dos registros `entregado` por cita, con el mismo proveedor.

La clínica pide que no se le cobren los SMS repetidos.

**Qué se esperaba:** un solo recordatorio por cita y canal.

---

Formaba parte de INC-2026-09: un reintento de Celery sin idempotencia que duplicó recordatorios a 1.200 pacientes de varias clínicas. Plataforma añadió una clave de idempotencia por cita y canal, de modo que un reintento ya no puede generar un segundo envío. A la clínica se le abonaron los 14 SMS duplicados (0,84 €) en la factura de octubre. Cerrado.
