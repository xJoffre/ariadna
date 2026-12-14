# Cobros a pacientes con Stripe

Turnos permite a las clínicas cobrar a sus pacientes con tarjeta a través de Stripe. Este artículo cubre las dudas de configuración y las devoluciones a pacientes. Para la suscripción de la clínica a Turnos, ver `cambiar-de-plan-y-facturacion.md`.

## Cómo se activa

Un administrador entra en **Ajustes > Cobros** y pulsa «Conectar con Stripe». Si la clínica no tiene cuenta de Stripe, la crea en ese mismo paso. El dinero va directamente a la cuenta de Stripe de la clínica; Teselia no lo recibe ni lo retiene en ningún momento.

Stripe pide a la clínica datos fiscales y una cuenta bancaria. Hasta que los valida, el estado en Turnos es «Pendiente de verificación» y no se puede cobrar. Si se queda ahí más de dos días, la clínica tiene que revisar su panel de Stripe: casi siempre falta un documento.

## Qué se puede cobrar hoy

- Cobro en recepción, con tarjeta, desde el detalle de la cita.
- Enlace de pago enviado al paciente por SMS o correo después de la cita. El enlace caduca a los 5 días; se puede reenviar desde la cita.

Todavía no se puede exigir el pago al reservar. Llega en el segundo trimestre de 2027. Si una clínica lo pide, dile la fecha prevista sin comprometer el día.

## Devoluciones a pacientes

Las hace la clínica, no soporte, desde **Detalle del cobro > Devolver**, por el total o una parte. Desde Turnos se pueden devolver cobros de los últimos 120 días; los más antiguos se devuelven desde el panel de Stripe de la clínica. El paciente ve el dinero en su tarjeta en un plazo de 5 a 10 días laborables, según su banco.

## Lo que soporte no hace

- No vemos ni pedimos datos de tarjetas. Si un paciente nos manda su número de tarjeta por correo, borra el mensaje del ticket y pídele que no lo vuelva a hacer.
- No resolvemos dudas sobre los ingresos en la cuenta bancaria de la clínica ni sobre las comisiones de Stripe: eso lo atiende el soporte de Stripe.
- Si un cobro aparece duplicado en Turnos pero una sola vez en Stripe, es un fallo nuestro: escala con la etiqueta `facturacion`.
