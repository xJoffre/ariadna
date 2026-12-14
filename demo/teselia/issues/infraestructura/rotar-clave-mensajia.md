+++
title = "La clave de API de Mensajia lleva sin rotar desde octubre de 2024"
labels = ["seguridad"]
state = "open"
+++

La revisión trimestral de secretos marca `prod/turnos/mensajia` como vencido: la clave actual se creó en octubre de 2024 y nuestro calendario pide rotarla cada año (ver `rotacion-secretos.md`).

El problema es que Mensajia solo admite una clave activa por cuenta. En cuanto generas la nueva, la antigua deja de funcionar, así que entre ese momento y el despliegue de las tareas con el secreto nuevo los SMS de Mensajia fallarían.

Plan propuesto:

1. Forzar Altavoz SMS en España y Portugal con los switches que describe `sms-proveedor-caido.md`.
2. Generar la clave nueva, guardarla en Secrets Manager y desplegar web y workers.
3. Enviar un SMS de prueba por Mensajia y devolver el tráfico.

Es mejor hacerlo un martes a media mañana, con todo el equipo disponible, que en la ventana de mantenimiento.

Además he abierto la petición MSJ-48213 con su soporte para que permitan dos claves simultáneas. Dicen que está en su plan para 2027.

— Nuria (con Hugo)
