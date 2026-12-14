# Base de datos sin conexiones libres

Responsable: Pablo Herrero. Escrito tras INC-2026-03.

## Síntomas

- Errores 500 en la web y en la app con `FATAL: sorry, too many clients already` o `remaining connection slots are reserved` en los logs.
- Salta la alarma `turnos-prod-rds-conexiones-p1`: más de 320 conexiones abiertas en la instancia principal durante 3 minutos. El límite está fijado en 400 (`max_connections`) en el grupo de parámetros.

## Cómo debería funcionar

Turnos nunca se conecta directamente a PostgreSQL. Las tareas web y los workers hablan con PgBouncer, que corre como servicio de ECS `turnos-prod-pgbouncer` (dos tareas detrás de un balanceador de red interno) y responde en `pgbouncer.prod.internal:6432`. PgBouncer trabaja en modo transacción, con `default_pool_size = 40` y hasta 2.000 conexiones de cliente, así que a PostgreSQL le llegan pocas conexiones aunque haya muchas tareas.

En INC-2026-03 un despliegue dejó `DATABASE_URL` apuntando al endpoint de RDS; cada tarea abrió sus propias conexiones y se agotaron enseguida. Desde entonces el CI de Turnos falla si `DATABASE_URL` no apunta a PgBouncer.

## Comprobaciones

1. Revisa `DATABASE_URL` en la definición de tarea que está en ejecución. Si no contiene `pgbouncer.prod.internal`, ya tienes la causa.
2. Entra en la consola de administración: `psql -h pgbouncer.prod.internal -p 6432 -U pgbouncer_admin pgbouncer` y ejecuta `SHOW POOLS;`. Si `cl_waiting` pasa de 50 durante varios minutos, hay más demanda que conexiones en el pool o hay transacciones que no terminan.
3. En la principal, busca transacciones largas:

   ```sql
   SELECT pid, now() - xact_start AS duracion, state, left(query, 80)
   FROM pg_stat_activity
   WHERE state <> 'idle'
   ORDER BY duracion DESC;
   ```

## Solución

- La app se salta PgBouncer: vuelve a la versión anterior (`despliegue-manual-rollback.md` si el pipeline no responde).
- Hay sesiones en `idle in transaction` desde hace más de 10 minutos: termínalas con `SELECT pg_terminate_backend(pid);` y apunta en el hilo del incidente qué consulta era.
- No subas `max_connections` durante el incidente: es un parámetro estático y obliga a reiniciar la instancia.

## A quién escalar

Si en 15 minutos no se recupera, declara P1 en #incidentes y llama a Pablo Herrero.
