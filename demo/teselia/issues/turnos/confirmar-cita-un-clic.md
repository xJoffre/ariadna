+++
title = "Confirmar la cita con un clic desde el recordatorio"
labels = ["mejora", "recordatorios"]
state = "open"
+++

Hoja de ruta 2027, primer trimestre. Flag: `recordatorios_confirmar_un_clic`. Responsable: Elena Roca.

Hoy el `{enlace}` del recordatorio abre una página donde el paciente ve la cita y elige confirmar o cancelar. Queremos que confirmar sea un solo toque y que recepción vea la cita como «Confirmada» en la agenda.

**Cuidado con las previsualizaciones:** WhatsApp, iMessage y los antivirus de correo abren los enlaces por su cuenta para generar la vista previa. Si una petición GET confirmara la cita, se confirmarían solas. Por eso:

- El GET nunca cambia nada: muestra la cita con un único botón grande «Confirmar».
- El botón hace un POST con el token firmado del enlace, sin pedir inicio de sesión.
- En WhatsApp, el botón de respuesta rápida «Confirmar» hace lo mismo.

**Antes de esto:** hay que arreglar el 404 del enlace en las citas reservadas desde la app, que ha escalado soporte.

**Métrica:** porcentaje de citas confirmadas antes de la hora y su relación con las ausencias.
