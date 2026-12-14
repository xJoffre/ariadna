+++
title = "Importación desde Gesden: los nombres con ñ y tildes salen rotos"
labels = ["escalado", "n3", "importacion"]
state = "closed"
+++

**Clínica:** Clínica Dental Arrieta (Logroño), plan Clínica. Alta nueva que lleva Sofía Lara. Ticket de Zendesk #50217.

**Qué pasa:** hemos importado su copia de Gesden, 3.412 pacientes. En 611 fichas los nombres y apellidos salen con caracteres extraños: «PeÃ±a» en lugar de «Peña», «MartÃ­nez» en lugar de «Martínez». Los teléfonos y las fechas están bien.

**Qué hemos probado ya:** deshicimos la importación y la repetimos con el mismo resultado. Una importación por CSV de prueba con los mismos nombres sale bien, así que parece cosa del importador de Gesden.

Bloquea la puesta en marcha, prevista para el 3 de noviembre.

---

El importador leía la copia de Gesden como UTF-8, pero las bases de datos de Gesden creadas antes de 2018 guardan el texto en Windows-1252. Ahora el importador detecta la codificación antes de leer. Se repitió la importación el 30 de octubre, la clínica revisó una muestra de fichas y arrancó en la fecha prevista. Cerrado.
