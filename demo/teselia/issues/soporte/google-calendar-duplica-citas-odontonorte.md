+++
title = "OdontoNorte: Google Calendar duplica la cita cuando se cambia de sede"
labels = ["escalado", "n3", "calendario"]
state = "open"
+++

**Clínica:** OdontoNorte (Bilbao), plan Red. Ticket de Zendesk #52031.

**Qué pasa:** cuando recepción cambia la sede de una cita, en el Google Calendar del profesional aparece el evento nuevo pero el antiguo no se borra. Afecta a los 6 profesionales que rotan entre las sedes de Indautxu y Deusto.

**Pasos para reproducir** (reproducido en `demo-soporte`):
1. Profesional con Google Calendar conectado y asignado a dos sedes.
2. Crear una cita en la sede A. Aparece en el calendario «Turnos».
3. Editar la cita y cambiarla a la sede B, misma hora.
4. En Google quedan dos eventos: el de la sede A y el de la sede B.

**Qué se esperaba:** un solo evento, actualizado con la nueva sede.

**Efecto secundario:** si el profesional borra a mano el evento viejo en Google, Turnos marca la cita como «Revisar» y recepción cree que se ha cancelado.

Cambiar solo la hora o el profesional funciona bien; el fallo es solo con el cambio de sede.
