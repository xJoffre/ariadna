+++
title = "Exportación a Outlook: las citas salen una hora antes desde el cambio de hora"
labels = ["escalado", "n3", "calendario"]
state = "closed"
+++

Desde el 25 de octubre, fin del horario de verano, tres clínicas (Centro Médico Turia entre ellas) ven en Outlook las citas una hora antes de lo que dice Turnos. Tickets de Zendesk #50588, #50602 y #50641.

Solo pasa en Outlook de escritorio para Windows; en Outlook en la web las horas son correctas. Lo hemos reproducido con la cuenta `demo-soporte`: una cita a las 10:00 aparece a las 9:00.

Mirando el archivo del enlace ICS, las fechas llevan `TZID=Europe/Madrid` pero el archivo no incluye el bloque `VTIMEZONE` que define esa zona. Sospechamos que Outlook de escritorio, sin ese bloque, aplica el horario de verano a todo el año.

---

Confirmado. Desde la versión del 4 de noviembre el ICS incluye el bloque `VTIMEZONE` con las reglas de horario de verano. Las clínicas tienen que esperar a que Outlook vuelva a leer el enlace; quien no quiera esperar puede regenerarlo y suscribirse de nuevo. Las tres clínicas confirmaron que ya ven bien las horas. Cerrado.
