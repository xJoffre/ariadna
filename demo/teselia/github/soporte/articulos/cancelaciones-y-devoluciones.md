# Bajas de clínicas y devoluciones

Procedimiento para N1 y N2 cuando una clínica quiere darse de baja de Turnos o pide que le devolvamos dinero.

## Baja de la suscripción

1. La baja la tiene que pedir por escrito un usuario con rol Administrador, por ticket o por correo. Si llama alguien de recepción, se le explica que necesitamos la petición del administrador.
2. Antes de tramitarla, ofrece una llamada con éxito de clientes (Sofía Lara). Si la clínica no la quiere, no se insiste.
3. Registra el motivo en HubSpot, en el campo «Motivo de baja» de la empresa. Es obligatorio: sin ese campo, el informe trimestral de bajas sale incompleto.
4. Tramita la baja en Stripe desde la consola interna. La clínica recibe un correo de confirmación con la fecha efectiva.

## Cuándo es efectiva

- **Pago mensual:** al terminar el mes ya pagado. No se devuelve la parte no usada.
- **Pago anual:** si la baja se pide en los primeros 14 días desde el cobro, se devuelve el importe completo. Después, la baja es efectiva al acabar el año pagado y no hay devolución proporcional.

## Qué pasa con los datos

Desde la fecha efectiva de baja, la clínica tiene 90 días para descargar una exportación completa (pacientes y citas en CSV) desde **Ajustes > Exportar datos**. Pasados los 90 días, los datos se borran de forma definitiva y no se pueden recuperar. Recuérdaselo siempre por escrito en la confirmación.

## Devoluciones por errores nuestros

Cobros duplicados, SMS cobrados por un fallo de Turnos o cuotas cobradas después de una baja ya tramitada:

- N2 puede devolver directamente en Stripe hasta 150 € por cliente y mes. Anótalo en el ticket con el importe y el motivo.
- Por encima de 150 €, la devolución la aprueba Carla Benítez antes de hacerla.
- Si el error viene de un fallo de Turnos, abre además un issue de escalado con la etiqueta `facturacion` para que no se repita.

Las devoluciones de cobros a pacientes son otra cosa: las hace la propia clínica, ver `cobros-a-pacientes-con-stripe.md`.
