+++
title = "Google Calendar: al cambiar la sede de una cita queda el evento antiguo"
labels = ["bug", "calendario"]
state = "open"
+++

Viene del escalado de soporte de OdontoNorte (ticket de Zendesk #52031). Al cambiar la sede de una cita, en el calendario «Turnos» del profesional aparece el evento nuevo y el antiguo no se borra. Cambiar la hora o el profesional funciona bien.

**Causa encontrada:** `sync_calendar` busca el evento existente filtrando por `turnos_id` y también por `sede_id`, herencia de la primera versión, cuando había un calendario por sede. Con la sede nueva no encuentra nada, crea un evento y deja el viejo. Si el profesional borra a mano el viejo, el aviso de borrado sí coincide por `turnos_id` y la cita pasa a «Revisar».

**Arreglo previsto:**

1. Buscar el evento solo por `turnos_id`.
2. Un comando de una sola vez para borrar los eventos huérfanos. Una consulta previa encuentra 1.130 en calendarios de 41 clínicas.
3. Ignorar el borrado de un evento cuya sede ya no coincide con la de la cita.

Prioridad alta: la clínica lleva semanas con el problema.
