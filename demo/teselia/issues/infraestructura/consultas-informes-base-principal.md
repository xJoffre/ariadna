+++
title = "Detectar consultas de informes que llegan a la base principal"
labels = ["observabilidad", "infra"]
state = "open"
+++

En INC-2026-12 los informes de ocupación tardaron más de 40 segundos porque se estaban ejecutando contra la principal. Nos enteramos por las quejas de las clínicas, no por una alarma. Quiero que la próxima vez lo veamos nosotros primero.

Propuesta:

1. Activar `log_min_duration_statement = 2000` (milisegundos) en el grupo de parámetros de la principal, que ahora lo tiene desactivado, y enviar ese log a CloudWatch Logs.
2. Un filtro de métrica que cuente las consultas del usuario de base de datos `turnos_informes`. Ese usuario solo debería conectarse a la réplica; cualquier consulta suya en la principal dispara una alarma p3.

Descartado: quitarle a `turnos_informes` el permiso de conexión en la principal. La réplica es física y hereda los roles y permisos de la principal, así que también lo perderíamos en la réplica.

Sergio estima que el log de consultas lentas añade unos 25 €/mes en CloudWatch. Lo hago yo cuando termine la prueba de restauración de enero.

— Pablo
