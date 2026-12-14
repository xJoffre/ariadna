# Teléfono de urgencias 24 horas del plan Red

Los clientes del plan Red tienen un teléfono de urgencias que funciona todos los días a cualquier hora: **960 88 24 24**. En horario de soporte lo atiende quien esté en la cola de N2; fuera de horario, la persona de guardia de soporte.

## Guardia de soporte

La guardia rota cada semana entre cinco personas de Clínicas y el relevo se hace los lunes a las 9:00. El calendario está en PagerDuty, en el servicio «Soporte Red». Quien está de guardia lleva el móvil de guardia y el portátil.

## Quién puede llamar

Solo los contactos autorizados que la clínica nos da en el alta, como máximo 3 por cuenta. Al descolgar, pide el nombre de la persona y el nombre de la clínica, y compruébalos en la ficha de HubSpot. Si quien llama no está en la lista, toma nota y responde por correo al administrador de la clínica.

## Qué es una urgencia

Es urgencia:
- No se puede entrar en Turnos o la agenda no carga.
- Los recordatorios del día siguiente no han salido.
- Fallan los cobros de muchos pacientes a la vez.

No es urgencia, y se atiende el siguiente día laborable: dudas de uso, facturas, altas de usuarios o cambios de configuración. Se abre el ticket igualmente y se le dice al cliente cuándo le responderemos.

## Si no puedes contestar

Las llamadas perdidas van a un buzón de voz que avisa por PagerDuty. Hay que devolver la llamada en 20 minutos como máximo.

## Si el fallo es de Turnos

Si compruebas que el problema no es de la clínica sino de Turnos, lanza una alerta en PagerDuty a la guardia de Plataforma y abre hilo en #incidentes. Tú sigues siendo el contacto con el cliente: le llamas cuando haya novedades, como mínimo cada hora.

## Registro

Cada llamada fuera de horario se registra en Zendesk con la etiqueta `telefono-24h` antes de acabar el turno de guardia, aunque se resolviera en dos minutos. Con esas etiquetas revisamos cada trimestre si el servicio se usa para lo que es.
