# Cambiar de plan y dudas de facturación

Preguntas que llegan a N1 cada semana. La suscripción se gestiona en **Ajustes > Facturación**, solo con rol Administrador.

## Subir de plan

El cambio es inmediato. Turnos cobra en ese momento la diferencia entre los dos planes por los días que quedan del periodo actual.

Ejemplo: una clínica en Básico pasa a Clínica el día 16 de un mes de 30 días. Quedan 15 días, así que paga (89 − 29) × 15 / 30 = 30 € más IVA. Desde el mes siguiente, la cuota completa del plan nuevo.

## Bajar de plan

Se aplica al empezar el siguiente periodo, nunca a mitad. Si la clínica tiene más profesionales activos de los que admite el plan nuevo, Turnos no deja confirmar el cambio hasta que desactive los que sobren. Es el caso típico de una clínica con 12 profesionales que quiere pasar de Red a Clínica.

## Facturas

- Se emiten el día de renovación y se descargan en PDF desde **Ajustes > Facturación > Facturas**.
- Si la clínica cambia sus datos fiscales, el cambio solo vale para las facturas futuras. Para corregir una ya emitida, N2 la anula en Stripe y emite otra con los datos buenos.
- Las peticiones de descuento no se tratan en soporte: pásalas a ventas o al gestor de cuenta.

## Pagos fallidos

Si falla el cobro de la tarjeta, Stripe lo reintenta tres veces durante una semana y Turnos avisa al administrador por correo cada vez. A los 21 días de impago la cuenta pasa a solo lectura: la clínica ve su agenda, pero no puede crear citas y no salen recordatorios. En cuanto se paga, todo vuelve a funcionar en unos minutos.

Si una clínica llama porque está en solo lectura, no hace falta escalar: basta con que actualice la tarjeta en **Ajustes > Facturación > Método de pago**.
