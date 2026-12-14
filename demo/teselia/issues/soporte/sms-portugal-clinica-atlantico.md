+++
title = "Clínica Atlântico: no se entrega ningún SMS desde primera hora"
labels = ["escalado", "n3", "sms", "portugal", "bloqueante"]
state = "closed"
+++

**Clínica:** Clínica Atlântico (Oporto), plan Clínica. Gestora: Beatriz Ruano. Ticket de Zendesk #45391.

2 de julio, 9:40 hora peninsular. Recepción dice que ningún paciente ha recibido el recordatorio desde las 7:00 hora de Lisboa. En **Envíos**, todos los SMS del día están en `fallido` con el motivo del proveedor `ROUTE_UNAVAILABLE`, y todos van a números +351. Hemos mirado dos clínicas españolas y sus SMS salen bien.

Marcado como bloqueante porque la clínica no tiene forma de avisar a los pacientes de mañana. Beatriz está en contacto con ellos por teléfono.

---

Se gestionó como INC-2026-07. Mensajia dejó de entregar en Portugal y el cambio a Altavoz SMS todavía era manual, así que no se hizo hasta pasadas cinco horas. Los recordatorios fallidos del día se reenviaron por Altavoz SMS esa misma tarde. En agosto la conmutación pasó a ser automática. Cerrado.
