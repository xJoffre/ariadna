+++
title = "La app de pacientes se cierra al abrir una cita con pago pendiente en Android 14"
labels = ["escalado", "n3", "app-movil"]
state = "open"
+++

**Clínica:** OdontoNorte (Bilbao), plan Red. Tickets de Zendesk #52288, #52301 y #52340; la clínica dice que en recepción le han llegado unas veinte quejas de pacientes este mes.

**Qué pasa:** en Android 14, la app de pacientes se cierra de golpe al tocar en **Mis citas** una cita que tiene un cobro pendiente. Las citas sin cobro pendiente se abren bien. En iOS no pasa.

**Pasos para reproducir** (reproducido en un Samsung Galaxy A54 de pruebas):
1. Crear en `demo-soporte` una cita con enlace de pago enviado y sin pagar.
2. Entrar en la app con el móvil de ese paciente.
3. Ir a **Mis citas** y tocar la cita. La app se cierra sin mensaje.

**Dispositivos de los pacientes:** Samsung Galaxy A54 y A34, Xiaomi Redmi Note 12. Todos con Android 14 y la app en su última versión, la 4.12.

**Qué se esperaba:** ver el detalle de la cita con el aviso de cobro pendiente, como en iOS.

Es la queja que más se repite de esta clínica sobre la app.
