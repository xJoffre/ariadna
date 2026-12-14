+++
title = "Un paciente borrado por RGPD sigue saliendo en el informe de ocupación"
labels = ["escalado", "n3", "rgpd"]
state = "open"
+++

**Fecha límite: 20 de diciembre de 2026.**

**Clínica:** Espai Psicologia Russafa (Valencia), plan Clínica. Solicitud RGPD-2026-047, registrada el 20 de noviembre. Ticket de Zendesk #51102.

**Qué pasa:** el 27 de noviembre hicimos el borrado del paciente `pac_3fT81q` desde la consola interna. La ficha ya no existe y sus citas aparecen como anonimizadas en la agenda. Pero en el informe de ocupación de noviembre, al abrir el detalle por cita, siguen saliendo su nombre y apellidos en tres citas.

**Qué se esperaba:** que el informe muestre esas citas como «Paciente anonimizado», igual que la agenda.

Parece que el informe lee de una tabla o un resumen que el borrado no toca. No sabemos si pasa con otros pacientes borrados antes; si es así, habría más solicitudes afectadas en el registro.

Necesitamos el arreglo antes de la fecha límite. Si no llega a tiempo, avisaremos a la clínica para que lo comunique al paciente.
