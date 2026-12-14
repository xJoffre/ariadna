+++
title = "La guardia secundaria no recibió llamada en la escalada del 18 de octubre"
labels = ["guardias"]
state = "closed"
+++

El domingo 18 de octubre a las 3:12 saltó `turnos-prod-alb-5xx-p1`. La guardia principal no reconoció la alerta porque tenía el móvil en modo concentración sin excepción para PagerDuty. A los 15 minutos escaló a la secundaria, que tampoco se enteró: sus reglas de notificación eran solo push y correo, sin llamada. Marta reconoció a las 3:44, 32 minutos después del aviso.

El pico de errores se resolvió solo, pero si hubiera sido una caída real habríamos perdido media hora.

Propuesta:

- Revisar las reglas de notificación de todas las personas de la rotación.
- Hacer pruebas periódicas de llamada a principal y secundaria.

— Hugo

**Resuelto.** Revisadas las reglas de las 8 personas de la rotación y de Marta; cuatro no tenían llamada configurada. Las reglas mínimas obligatorias están ahora en `pagerduty.md`, junto con la prueba de llamada del primer lunes de cada mes. La primera, el 2 de noviembre, llegó bien a todo el mundo.
