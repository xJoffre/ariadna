# Google Calendar y Outlook

Código en `apps/integrations`. La versión para clínicas es el artículo `sincronizar-google-calendar.md` del repo `soporte`.

## Conexión

Cada profesional autoriza a Turnos con OAuth a gestionar el calendario «Turnos», que creamos nosotros, y a leer el libre/ocupado del resto de sus calendarios. El token de refresco se guarda cifrado con KMS en `google_credentials`. Si Google responde `invalid_grant`, la conexión pasa a «caducada» y el profesional recibe un único correo de aviso.

## De Turnos a Google

Cada cambio en una cita encola `sync_calendar` con `transaction.on_commit`, de modo que nunca se sincroniza un cambio que luego se deshace. El evento guarda el id de la cita en `extendedProperties.private.turnos_id` y un contador `turnos_version` que sube con cada cambio hecho en Turnos.

## De Google a Turnos

- **Calendario «Turnos».** Google nos avisa por notificaciones push en `/webhooks/google-calendar/` y pedimos los cambios con el `syncToken` guardado. Los canales de aviso caducan: la tarea `renew_calendar_channels` renueva cada noche, a las 3:30, los que vencen en menos de 48 horas.
- **Resto de calendarios.** Aquí no hay push. `pull_busy_blocks` consulta el libre/ocupado cada 5 minutos y guarda las franjas en `calendar_busy_blocks`. De ahí salen los «hasta 5 minutos» que contamos a las clínicas.
- Si Google responde 410 al usar un `syncToken`, se hace una sincronización completa del periodo: 30 días atrás y 12 meses adelante.

## Conflictos

Turnos es la fuente de verdad. Desde Google solo viaja la hora de la cita.

| Caso | Qué hace Turnos |
|---|---|
| El evento se mueve en Google a un hueco libre | Mueve la cita y avisa al paciente |
| Se mueve a un hueco ocupado o fuera del horario de la sede | No mueve la cita, devuelve el evento a su hora y manda un correo al profesional |
| Se cambia el título o la descripción en Google | Se sobrescribe en la siguiente sincronización |
| La cita cambia en los dos lados entre dos sincronizaciones | Si el `turnos_version` del evento es menor que el de la base, gana Turnos; el cambio de Google queda en el historial |
| El evento se borra en Google | Estado «Revisar», nunca cancelación |

Fallo conocido: al cambiar la sede de una cita, el evento antiguo se queda en Google. Hay un issue abierto.

## Outlook

Solo exportación. Cada profesional tiene un enlace ICS privado, `/ical/<token>.ics`, que se genera al vuelo y se cachea 15 minutos. Desde noviembre de 2026 incluye el bloque `VTIMEZONE`. Regenerar el enlace cambia el token y el antiguo pasa a responder 404 al momento.
