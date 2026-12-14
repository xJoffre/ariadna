+++
title = "Las alarmas de staging llenan #plataforma de ruido"
labels = ["observabilidad", "guardias"]
state = "closed"
+++

Las alarmas de staging publican en #plataforma igual que las p3 de producción. En la semana del 2 de noviembre hubo 140 avisos de staging, la mayoría provocados por el apagado nocturno: al bajar las tareas a cero salta la alarma de tareas por debajo del mínimo, y al encender por la mañana vuelve a OK.

Con tanto mensaje se nos pasó por alto durante casi un día una p3 real de producción, el retraso de la réplica del miércoles 4.

Propuesta: que las alarmas de staging no avisen en ningún canal. Si alguien quiere ver el estado de staging, que mire su panel.

— Pablo

**Resuelto el 13 de noviembre.** El módulo de alarmas tiene una variable `notificar`, que en staging vale `false`. Las alarmas siguen existiendo y se ven en el panel `turnos-staging`, pero no envían nada. La semana siguiente #plataforma recibió 9 avisos en total, todos de producción.
