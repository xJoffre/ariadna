+++
title = "Pago al reservar"
labels = ["mejora", "pagos"]
state = "open"
+++

Hoja de ruta 2027, segundo trimestre. Objetivo: disponible antes del 30 de junio. Responsable de producto: Diego Salas. Responsable técnico: Javier Ortega. Flag: `pagos_al_reservar`.

**Qué es:** cuando un paciente reserva desde la app o desde la web de la clínica, puede tener que pagar en ese momento la cita completa o una señal. Cada clínica lo decide por tipo de servicio.

**Decisiones tomadas:**

- Cargos directos en la cuenta conectada de la clínica, como el resto de cobros a pacientes.
- El hueco queda retenido 10 minutos mientras el paciente paga. Si no paga, se libera y la reserva se anula.
- Si la cuenta de Stripe de la clínica no puede cobrar (`account.updated`), la opción se desactiva sola y se avisa a la clínica.

**Preguntas abiertas:**

- Qué pasa con la señal si el paciente cancela con poca antelación. Propuesta: lo decide la clínica en su política de cancelación.
- Cómo se ve en el informe de ausencias una cita pagada a la que no acude el paciente.

**Depende de:** particionar `appointment_events` antes del lanzamiento.
