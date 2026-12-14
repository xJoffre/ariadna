+++
title = "El informe de ocupación tarda más de 40 segundos y a veces da error"
labels = ["escalado", "n3", "informes"]
state = "closed"
+++

**Clínicas:** Clínica Dental Sonrisa (Valencia, 4 sedes) y Red Fisio Levante (Alicante, 9 sedes), las dos del plan Red. Tickets de Zendesk #51990 y #51996.

**Qué pasa:** desde el 1 de diciembre, el informe de ocupación mensual tarda entre 45 y 60 segundos en cargar. Una de cada tres veces acaba en una pantalla de error. Antes tardaba unos segundos.

**Códigos de error:** 3b9f20aa-71 y 3ba0c4e2-05, los dos del 1 de diciembre por la tarde.

Lo hemos avisado también en #incidentes porque afecta a varias clínicas.

---

Se trató como INC-2026-12, de prioridad P3. Desde un cambio reciente, las consultas de los informes iban a la base de datos principal en lugar de a la réplica de lectura. Plataforma las volvió a dirigir a la réplica y el informe de ocupación de Red Fisio Levante, el más pesado, carga ahora en unos 3 segundos. Las dos clínicas lo han confirmado. Cerrado.
