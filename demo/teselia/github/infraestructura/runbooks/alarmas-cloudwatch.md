# Alarmas de CloudWatch

Responsable: Pablo Herrero.

## Nombres y severidad

Cada alarma se llama `turnos-<entorno>-<componente>-<métrica>-<severidad>`, por ejemplo `turnos-prod-alb-5xx-p1`. La severidad del nombre decide a dónde va el aviso:

- `p1` y `p2`: PagerDuty, a quien esté de guardia (ver `pagerduty.md`).
- `p3`: solo un mensaje en #plataforma, sin despertar a nadie.
- Alarmas de staging: no avisan a ningún sitio. Solo se ven en el panel `turnos-staging`.

## Alarmas generales de producción

| Alarma | Umbral | Severidad |
|---|---|---|
| Errores 5xx del balanceador | Más del 2 % de las peticiones durante 5 minutos | p1 |
| Latencia p95 del balanceador | Más de 1,5 s durante 10 minutos | p2 |
| Tareas de ECS en ejecución | Por debajo del mínimo del servicio durante 5 minutos | p2 |
| CPU de la base principal | Más del 80 % durante 15 minutos | p2 |
| Espacio libre en RDS | Menos del 20 % del disco | p2 |
| Recordatorios enviados | Ninguno en 30 minutos entre las 7:00 y las 22:00 | p2 |

Las alarmas de un componente concreto (conexiones de PostgreSQL, retraso de la réplica, colas de Celery, certificados, conmutación de SMS) se explican en el runbook de ese componente y no se repiten aquí.

La última de la tabla es una alarma de latido: si deja de llegar la métrica, también salta. Por eso lleva `treat_missing_data = "breaching"`; el resto usa `notBreaching`.

## Reglas para crear o cambiar una alarma

1. Se crean con el módulo `terraform/modulos/alarmas`, nunca desde la consola.
2. La descripción de la alarma incluye el enlace al runbook que hay que seguir. Una alarma sin runbook no se aprueba en revisión.
3. Antes de poner p1, pregúntate si despertarías a alguien a las 4:00 por eso. Si la respuesta es «depende», es p2.
4. Si una alarma salta más de 3 veces en un mes sin que haya que hacer nada, en la siguiente revisión mensual se ajusta el umbral o se borra. Una alarma que todo el mundo ignora es peor que no tenerla.

## Revisión mensual

El primer jueves de cada mes, quien terminó guardia la semana anterior y Pablo Herrero repasan las alarmas que saltaron en el mes y deciden qué ajustar. Las decisiones se apuntan en un issue con la etiqueta `observabilidad`.
