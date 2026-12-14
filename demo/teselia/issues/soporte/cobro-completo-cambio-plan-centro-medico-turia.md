+++
title = "Centro Médico Turia: se cobra el plan Clínica entero al subir desde Básico"
labels = ["escalado", "n3", "facturacion"]
state = "closed"
+++

**Clínica:** Centro Médico Turia (Valencia). Pasó del plan Básico al plan Clínica el 12 de mayo. Ticket de Zendesk #44102.

**Qué pasa:** Stripe le ha cobrado 89 € completos el 12 de mayo, además de los 29 € del Básico que ya había pagado el día 1.

**Qué se esperaba:** el prorrateo de los 20 días que quedaban del mes, (89 − 29) × 20 / 31 = 38,71 €. La diferencia cobrada de más es de 50,29 €.

La clínica dice que hizo el cambio desde el enlace «Cambiar plan» del correo de bienvenida, no desde **Ajustes > Facturación**. Lo hemos repetido así en `demo-soporte` y pasa lo mismo.

---

El enlace del correo llevaba a la pantalla antigua de planes, que creaba una suscripción nueva en Stripe en lugar de modificar la existente. Javier Ortega retiró esa pantalla el 20 de mayo y el enlace ahora lleva a **Ajustes > Facturación**. Clara Vidal devolvió los 50,29 € desde Stripe y canceló la suscripción duplicada. Cerrado.
