+++
title = "Retirar el flag calendario_bloqueos_google"
labels = ["deuda-tecnica", "calendario"]
state = "closed"
+++

Revisión mensual de flags del 2 de noviembre.

`calendario_bloqueos_google` está activo para todas las clínicas desde el 3 de agosto, así que ya pasa de los 90 días. Es el flag que protegía que los eventos de los demás calendarios de Google bloquearan huecos en la agenda de Turnos.

Pasos, en dos despliegues:

1. Quitar las llamadas a `flag_is_active` en `apps/integrations/sync.py` y en la plantilla de ajustes del profesional, y borrar las pruebas del estado apagado.
2. En el despliegue siguiente, borrar el registro del flag con una migración de datos.

— Hugo

**Hecho.** El código se quitó el 10 de noviembre y el registro se borró el 11. Ninguna alarma ni ticket relacionado en la semana siguiente. Cerrado.
