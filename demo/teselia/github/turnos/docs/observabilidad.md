# Observabilidad

Autor: Pablo Herrero. Cómo ver qué está haciendo Turnos en producción. Las alarmas y sus umbrales no están aquí, sino en `alarmas-cloudwatch.md` del repo `infraestructura`.

## Logs

- Una línea JSON por evento, a CloudWatch Logs: `/ecs/turnos-prod-web`, `/ecs/turnos-prod-worker` y `/ecs/turnos-prod-webhooks`.
- Cada línea lleva `request_id`, `clinic_id` y `user_id`. Las tareas de Celery añaden `task_id` y el `request_id` de la petición que las encoló, así que una cita se puede seguir desde la web hasta el envío del recordatorio.
- Nunca se registran nombres de pacientes, teléfonos, correos ni notas. El filtro `PiiScrubFilter` enmascara lo que parezca un teléfono o un correo (`+34 6** *** *12`), pero es una red de seguridad, no una licencia.
- En producción el nivel es `INFO`. `DEBUG` no se activa nunca en producción.

## Encontrar una petición

El código de error que ve una clínica, por ejemplo `3b9f20aa-71`, son los 11 primeros caracteres del `X-Request-Id`. En CloudWatch Logs Insights:

```
fields @timestamp, level, message, path, status
| filter request_id like /^3b9f20aa-71/
| sort @timestamp asc
```

Las consultas que más usamos están guardadas en Logs Insights con el prefijo `turnos/`.

## Métricas

Las métricas de negocio se publican desde el propio log con el formato EMF de CloudWatch, en el espacio de nombres `Turnos/App`: recordatorios enviados por canal y proveedor, tasa de entrega por país, cobros y duración de los informes. El tamaño de las colas de Celery lo publica `report_queue_sizes` cada minuto.

Regla: `clinic_id` nunca va como dimensión de una métrica. Con 340 clínicas, cada dimensión multiplica las series y la factura de CloudWatch. El detalle por clínica se saca de los logs.

## Trazas

OpenTelemetry, con el colector de AWS (ADOT) como contenedor auxiliar en cada tarea de ECS y envío a X-Ray. Guardamos el 5 % de las peticiones y el 100 % de las que acaban en 5xx o tardan más de 2 segundos. Las trazas incluyen las consultas SQL, sin parámetros, y las llamadas a Stripe, Mensajia, Altavoz SMS, SES, Meta y Google.

## Paneles

| Panel de CloudWatch | Para qué |
|---|---|
| `turnos-prod-general` | Peticiones, errores, latencia p95 y tareas de ECS. El primero que se abre en guardia |
| `turnos-sms` | Entrega por país y proveedor, y conmutaciones |
| `turnos-celery` | Tamaño y antigüedad de cada cola, tareas por minuto |
| `turnos-bd` | CPU, conexiones de PgBouncer, retraso de la réplica y consultas lentas |
| `turnos-staging` | Lo mismo para staging |

Una métrica nueva entra en el mismo pull request que el código que la emite. Los paneles viven en Terraform, así que añadirla a un panel es un segundo pull request en `infraestructura`.
