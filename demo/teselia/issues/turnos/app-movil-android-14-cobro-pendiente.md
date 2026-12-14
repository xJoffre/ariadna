+++
title = "Android 14: la app se cierra al abrir una cita con cobro pendiente"
labels = ["bug", "app-movil"]
state = "open"
+++

Viene del escalado de soporte de OdontoNorte. Con la versión 4.12, la app se cierra al tocar una cita con cobro pendiente. Todos los pacientes que lo han reportado tienen Android 14. En iOS y en Android 13 funciona bien.

Tomás Vidal lo ha reproducido en el móvil Android de gama media del laboratorio. El informe de Google Play Console da:

```
SecurityException: One of RECEIVER_EXPORTED or RECEIVER_NOT_EXPORTED
should be specified when a receiver isn't being registered exclusively
for system broadcasts
```

La traza apunta al módulo que precarga la pestaña del navegador para el enlace de pago al abrir el detalle de la cita. La versión de esa librería que entró en la 4.12 registra un receptor sin esa marca, y desde Android 14 eso cierra la app.

**Plan:** volver a la versión anterior de la librería o parchearla, y quitar la precarga: basta con abrir la pestaña al pulsar «Pagar». Comprobar también en Android 15.

Responsable: Lola Méndez. Objetivo: versión 4.13, con la publicación escalonada habitual.
