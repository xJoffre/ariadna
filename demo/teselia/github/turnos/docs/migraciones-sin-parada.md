# Migraciones sin parada: un ejemplo de verdad

Autor: Pablo Herrero.

La regla está en [base de datos](base-de-datos.md): primero se añade, luego se cambia el código y al final se borra lo viejo en otro despliegue. Como la regla sola no ayuda mucho la primera vez, aquí cuento paso a paso cómo renombré `patients.phone` a `patients.mobile_phone` en mayo de 2026.

La tabla `patients` tenía 2,1 millones de filas. Un `RENAME COLUMN` es instantáneo en PostgreSQL, pero durante el canario conviven la versión vieja y la nueva del código, y la vieja seguiría buscando `phone`. Así que no vale.

## Despliegue 1: añadir

```sql
ALTER TABLE patients ADD COLUMN mobile_phone varchar(20) NULL;
```

Nula y sin valor por defecto, así que no reescribe la tabla. El código empieza a escribir en las dos columnas y sigue leyendo de `phone`.

## Entre medias: copiar

Los datos no se copian en una migración, sino con un comando aparte que va por lotes:

```
./manage.py backfill_column patients phone mobile_phone --batch 5000 --sleep 0.5
```

Lotes de 5.000 filas y medio segundo de pausa para que la réplica no se quede atrás. Tardó 41 minutos y la réplica no pasó de 3 segundos de retraso.

## Despliegue 2: leer de la nueva

El código lee de `mobile_phone` y sigue escribiendo en las dos. El índice se crea sin bloquear la tabla con `AddIndexConcurrently`, en una migración con `atomic = False`.

## Despliegue 3: dejar de escribir en la vieja

`phone` desaparece del modelo con `SeparateDatabaseAndState`: Django la olvida sin tocar la base.

## Despliegue 4: borrar, una semana después

```sql
ALTER TABLE patients DROP COLUMN phone;
```

Esperamos una semana por si había que volver atrás a una versión que todavía la usaba.

## Lo que aplicamos siempre

- Las migraciones se conectan directamente a PostgreSQL, no a través de PgBouncer, y con `lock_timeout = '3s'`. Si no consiguen el bloqueo en 3 segundos, fallan y se reintentan, en lugar de dejar una cola de consultas esperando detrás.
- Ni `NOT NULL` ni claves foráneas validadas de golpe en tablas grandes: se crean con `NOT VALID` y se validan en otra migración.
- El CI ejecuta `sqlmigrate` sobre cada migración nueva y avisa si ve operaciones peligrosas en las tablas de `config/large_tables.py`.

El próximo caso grande es el particionado de `appointment_events` antes del pago al reservar. Seguirá la misma pauta, con una tabla nueva particionada en lugar de una columna.
