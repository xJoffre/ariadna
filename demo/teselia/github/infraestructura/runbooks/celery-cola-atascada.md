# Cola de Celery atascada

Responsable: Hugo Camps.

Turnos usa Celery con Redis (ElastiCache) como broker. Hay tres colas: `recordatorios` (envío de SMS y correos), `informes` y `default` para todo lo demás. Los workers son el servicio de ECS `turnos-prod-worker`.

## Síntomas

- Alarma `turnos-prod-celery-recordatorios-p2`: más de 5.000 mensajes pendientes en la cola `recordatorios` durante 10 minutos.
- Soporte avisa de clínicas cuyos pacientes reciben los recordatorios tarde o no los reciben.

## Diagnóstico

1. Tamaño de cada cola: `redis-cli -h redis.prod.internal LLEN recordatorios` (y lo mismo con `informes` y `default`).
2. ¿Hay workers vivos? `celery -A turnos inspect ping`. Si nadie contesta, revisa en ECS si las tareas se reinician en bucle; en los logs de `/ecs/turnos-prod-worker` busca `OOMKilled` o errores al arrancar.
3. ¿Trabajan pero despacio? `celery -A turnos inspect active`. Si casi todas las tareas activas son `enviar_sms` esperando respuesta, el problema es el proveedor de SMS: sigue `sms-proveedor-caido.md`.
4. Memoria de Redis: si `DatabaseMemoryUsagePercentage` pasa del 90 %, avisa ya. Redis está configurado con `maxmemory-policy noeviction`: cuando se llena rechaza mensajes nuevos en vez de borrar los que tiene, y Turnos empieza a fallar al encolar.

## Solución

- Workers que se caen por memoria: fuerza un despliegue nuevo para reiniciarlos (`aws ecs update-service --cluster turnos-prod --service turnos-prod-worker --force-new-deployment`) y abre un issue para revisar la tarea que consume tanto.
- Atasco por volumen, típico de los lunes por la mañana: añade workers siguiendo `escalar-ecs.md`.
- Una tarea concreta que falla y se reintenta sin parar: localízala en los logs y apártala a la cola `recordatorios_cuarentena` con `scripts/mover-cola.py --tarea <nombre>`. Después avisa a Elena Roca para decidir qué hacer con esos recordatorios.

## Nunca purgues la cola de recordatorios

`celery purge` borra mensajes que ya no se enviarán, y cada uno es el recordatorio de un paciente. Desde INC-2026-09 el envío es idempotente: reencolar o reintentar no produce duplicados, así que ante la duda es más seguro reencolar que borrar.

Si en 30 minutos la cola no baja, declara P2 en #incidentes y avisa a soporte para que puedan responder a las clínicas.
