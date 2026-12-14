+++
title = "El recibo de una devolución parcial muestra el importe total del cobro"
labels = ["bug", "pagos"]
state = "closed"
+++

Una clínica devuelve 20 € de un cobro de 55 € y el paciente recibe un correo que dice «Te hemos devuelto 55,00 €». En Stripe la devolución es correcta, de 20 €, y el historial de la cita en Turnos también. Solo está mal el recibo.

**Causa:** el recibo se genera al procesar `charge.refunded` y la plantilla usa `charge.amount`, el importe original del cobro. Tampoco serviría `amount_refunded`, que es acumulado: con dos devoluciones parciales, el segundo recibo mostraría la suma de las dos.

**Esperado:** cada recibo muestra el importe de su devolución.

---

La plantilla usa ahora el importe del objeto de la devolución, que buscamos por el identificador que guardamos al crearla. Prueba nueva con dos devoluciones parciales seguidas sobre el mismo cobro. Lo corrigió Javier Ortega, con dos aprobaciones, una de ellas de Plataforma, como toca en `apps/payments`. Desplegado el 19 de noviembre. Cerrado.
