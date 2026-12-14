# PagerDuty: escalado y horarios

Preguntas frecuentes sobre cómo tenemos configurado PagerDuty. Las normas de la guardia (turnos, tiempos de respuesta y compensación) están en `guardias.md`. Responsable: Hugo Camps.

**¿Qué servicios hay?**
Tres. `Turnos producción` recibe las alarmas p1 y p2 de CloudWatch. `Recordatorios` recibe la conmutación de SMS y las alarmas de las colas de Celery. `Seguridad` recibe los avisos de GuardDuty y los inicios de sesión de emergencia, y no va a la guardia sino a Nuria Gil.

**¿Cómo funciona la escalada?**
Los dos primeros servicios usan la política «Plataforma»:

1. Guardia principal.
2. Si no reconoce la alerta en 15 minutos, la guardia secundaria, que es quien hizo la guardia la semana anterior.
3. A los 30 minutos sin reconocer, Marta Ruiz.

Si nadie la reconoce después de los tres niveles, la política vuelve a empezar una vez más.

**¿Qué reglas de notificación tengo que tener en mi perfil?**
Las alertas p1 y p2 son de urgencia alta. Para ellas, el mínimo obligatorio es: notificación push al instante, SMS al minuto y llamada de teléfono a los 3 minutos. Añade el número de PagerDuty a los contactos que pueden saltarse el modo No molestar de tu móvil.

**¿Cómo cambio una semana de guardia?**
Además de acordar el cambio y avisar a Marta Ruiz, crea un override en el horario «Plataforma principal» a nombre de quien te cubre. Si solo lo habláis en Slack, PagerDuty te seguirá llamando a ti.

**¿Y si voy a estar sin cobertura un par de horas?**
Haz un override de esas horas a otra persona de la rotación, por ejemplo durante un vuelo. Pídeselo antes; no vale ponerlo sin avisar.

**¿Cómo sé quién está de guardia ahora?**
Escribe `/pd oncall` en cualquier canal de Slack o abre la app de PagerDuty.

**¿Debo resolver la alerta a mano?**
No hace falta. Las alertas de CloudWatch se resuelven solas cuando la alarma vuelve a OK. Si la resuelves a mano mientras la alarma sigue activa, no volverá a avisar hasta que se recupere y falle de nuevo, así que espera a que esté en OK.

**¿Hay pruebas?**
El primer lunes de cada mes, a las 11:00, Hugo Camps lanza una alerta de prueba a la guardia principal y a la secundaria para comprobar que las llamadas llegan.
