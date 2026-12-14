+++
title = "Los recordatorios de las sedes de Canarias muestran la hora de la península"
labels = ["bug", "recordatorios"]
state = "closed"
+++

Escalado por soporte: una clínica de fisioterapia con sede en Las Palmas dice que sus pacientes reciben «Te esperamos mañana a las 11:00» para citas de las 10:00.

El envío sale a su hora correcta; lo que está mal es el texto. Al sustituir `{hora}` y `{fecha}` en la plantilla se usa `TIME_ZONE` de settings (`Europe/Madrid`) en lugar de la zona de la sede (`Atlantic/Canary`). Empezó con la versión del 3 de febrero, que cambió el motor de plantillas de los recordatorios. Afecta también a las sedes portuguesas, que tienen la misma hora que Canarias, aunque ninguna lo ha reportado todavía.

**Esperado:** la hora del mensaje es la de la sede, siempre.

---

Corregido con `timezone.localtime(cita.start_at, sede.tz)` en el renderizado de plantillas, más una prueba con `time-machine` que cubre las tres zonas, incluido el día del cambio de hora. Desplegado el 12 de febrero. La clínica lo confirmó con los recordatorios del día siguiente. Cerrado.
