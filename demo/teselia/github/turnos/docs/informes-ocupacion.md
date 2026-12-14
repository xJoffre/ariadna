# Informes de ocupación y réplica de lectura

Código en `apps/reports`. Responsable técnico: Pablo Herrero.

## Qué se calcula

La ocupación de una agenda es el cociente entre los minutos con cita y los minutos disponibles. Los minutos disponibles son el horario publicado del profesional en esa sede menos los festivos y los bloqueos. Las franjas ocupadas que llegan de Google Calendar cuentan como bloqueo y se restan del denominador: un profesional que bloquea su tarde para otra cosa no ve bajar su ocupación.

Las ausencias y las cancelaciones con menos de 24 horas de antelación cuentan como minutos ocupados, porque el hueco ya no se pudo vender. Además aparecen en el informe de ausencias.

El cálculo es por profesional, sede y día; las vistas semanales y mensuales suman días. En pantalla se pueden pedir como mucho 13 meses, para comparar un mes con el mismo del año anterior. Un rango mayor se pide como exportación CSV: se genera en la cola `informes` y la clínica recibe por correo un enlace válido durante 7 días.

## A qué base va cada consulta

Todo lo de informes se lee de la réplica, `turnos-prod-replica`, con el usuario de base de datos `turnos_informes` y el alias `replica` de `DATABASES`.

El router de base de datos manda a la réplica solo los modelos de `apps/reports`. Por ahí se coló INC-2026-12, cuando las consultas de ocupación se movieron a `scheduling`. Para que no vuelva a depender de en qué app vive el código:

- Toda función que alimenta un informe lleva el decorador `@read_replica` (entra antes del 18 de diciembre). Marca el contexto para que el router mande a la réplica todas las lecturas hechas dentro.
- Escribir dentro de una función decorada lanza `ReplicaWriteError`.
- No hay vuelta atrás a la principal. Si la réplica se queda atrás, se activa el switch `informes_pausados` siguiendo el runbook `replica-retraso.md`.

## Caché

El resultado se guarda en Redis 10 minutos por clínica y combinación de filtros. Un cambio de citas no invalida la caché; por eso el pie del informe dice «Datos de las HH:MM». Si la réplica lleva más de 5 minutos de retraso, el pie añade: «Puede que las citas de los últimos minutos aún no aparezcan».

## Antes de añadir un informe nuevo

1. La consulta va en `apps/reports/queries.py`, con `@read_replica`.
2. Pásale `EXPLAIN (ANALYZE, BUFFERS)` en una base de prueba (ver [staging](entorno-staging.md)) con los datos de Red Fisio Levante, la clínica con más volumen, y con todas sus sedes a la vez. Si tarda más de 1 segundo, pega el plan en el pull request.
