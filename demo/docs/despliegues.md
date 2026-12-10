# Despliegues

Turnos se despliega a producción de lunes a jueves. Los viernes solo se despliega antes de las 13:00, y nunca la víspera de un festivo, salvo que se trate de una corrección urgente de un P1.

Cada despliegue pasa primero por un canario: la nueva versión recibe el 10 % del tráfico durante 30 minutos. Si la tasa de errores sube por encima del 1 %, la vuelta atrás es automática.

Los despliegues se lanzan desde el pipeline de CI al hacer merge en main y se anuncian solos en el canal #despliegues. Para volver atrás a mano se usa el botón de rollback del pipeline.
