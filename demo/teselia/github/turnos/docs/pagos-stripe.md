# Pagos con Stripe

Turnos usa Stripe para dos cosas que no conviene mezclar:

- **Suscripciones de las clínicas a Teselia**, con Stripe Billing, en la cuenta de Stripe de Teselia.
- **Cobros de las clínicas a sus pacientes**, con Stripe Connect. Cada clínica conecta su propia cuenta y los cobros se crean como cargos directos en ella: el dinero nunca pasa por Teselia.

Responsable técnico: Javier Ortega. Código: `apps/payments`. Todo cambio en esa carpeta necesita dos aprobaciones (ver [revisión de código](revision-codigo.md)). El pago al reservar llega en el segundo trimestre de 2027 y tiene su propio issue.

## Webhooks

Stripe nos avisa en `https://api.turnos.example/webhooks/stripe/`. El endpoint:

1. Verifica la firma de la cabecera `Stripe-Signature`. Hay dos secretos: uno para los eventos de la cuenta de Teselia y otro para los de las cuentas conectadas.
2. Inserta el evento en `stripe_events` con su `id` como clave primaria (`INSERT ... ON CONFLICT DO NOTHING`). Si ya estaba, responde 200 y no hace nada más: Stripe puede repetir un evento, incluso dos veces casi a la vez.
3. Responde 200 en el acto y procesa el evento en una tarea de Celery.

Si respondemos con error, Stripe reintenta durante tres días. Eventos que procesamos:

| Evento | Qué hacemos |
|---|---|
| `payment_intent.succeeded` | Marca la cita como pagada y envía el recibo |
| `payment_intent.payment_failed` | Avisa a la clínica en su panel |
| `charge.refunded` | Actualiza la devolución en el historial de la cita |
| `account.updated` | Sincroniza si la cuenta conectada puede cobrar |
| `invoice.payment_failed` | Arranca el aviso de impago de la suscripción |

`stripe_events` se conserva 400 días, por si hay que reconstruir un cobro durante una disputa.

## Llamadas a Stripe

Toda llamada que crea algo (cobros, devoluciones, suscripciones) lleva la cabecera `Idempotency-Key`, formada por el tipo de operación y nuestro identificador interno, por ejemplo `refund-<id de la devolución>`. Así, un reintento de la tarea nunca crea un segundo cobro.

## Devoluciones

Las inicia la clínica desde el detalle del cobro, por el total o una parte, dentro del plazo que explica el artículo `cobros-a-pacientes-con-stripe.md` del repo `soporte`. Turnos crea la devolución en la cuenta conectada y la da por hecha cuando llega `charge.refunded`, no antes.

## En local y en staging

Siempre en modo de prueba. Para recibir webhooks en local: `stripe listen --forward-to localhost:8000/webhooks/stripe/`. La tarjeta `4000 0000 0000 9995` simula un pago rechazado por fondos insuficientes.
