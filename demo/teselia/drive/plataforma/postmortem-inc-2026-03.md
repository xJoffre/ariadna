+++
title = "Postmortem INC-2026-03: caída por agotamiento de conexiones a PostgreSQL"
access = ["plataforma"]
format = "pdf"
+++

# Postmortem INC-2026-03: caída por agotamiento de conexiones a PostgreSQL

Severidad P1. Duración: 47 minutos. Redacta: Pablo Herrero. Versión revisada y firmada por Lucía Ferrer el 19 de marzo de 2026.

## Resumen

El sábado 14 de marzo de 2026 Turnos dejó de responder entre las 10:14 y las 11:01. La base de datos principal había llegado a su límite de 500 conexiones porque un despliegue del día anterior conectó la aplicación directamente a PostgreSQL, sin pasar por PgBouncer.

## Cronología (hora de Valencia)

- Viernes 13, 12:20: se despliega el PR #4127, que reorganiza las variables de entorno de ECS. `DATABASE_URL` pasa a apuntar al puerto 5432 de la base principal en vez de al 6432 de PgBouncer. El canario pasa sin errores.
- Sábado 14, 10:14: PagerDuty avisa de errores 5xx por encima del 30 %. Hugo Camps, de guardia, confirma a las 10:19.
- 10:31: Marta Ruiz toma el mando en #incidentes. Hay 500 conexiones abiertas y cientos de errores `too many clients`.
- 10:44: se descarta el rollback porque el despliegue incluía una migración; se decide corregir solo la variable.
- 10:56: nueva definición de tarea con `DATABASE_URL` hacia PgBouncer.
- 11:01: errores por debajo del 1 %. Fin del incidente.

## Causa raíz

Sin PgBouncer, cada contenedor web y cada worker de Celery abre sus propias conexiones persistentes. El viernes por la tarde el tráfico era bajo y el canario, con el 10 % del tráfico, no se acercó al límite. El sábado por la mañana el autoescalado subió a 22 tareas web y la suma pasó de 500 conexiones.

## Impacto

- Falló el 38 % de las peticiones: no se podían reservar ni consultar citas.
- 112 tickets en Zendesk y 9 llamadas al teléfono de urgencias del plan Red.
- Sin pérdida de datos. Los recordatorios se retrasaron, pero salieron todos antes de las 12:00.

## Qué salió bien

- La alerta saltó en menos de un minuto y la guardia respondió dentro del plazo de un P1.
- Corregir la variable fue más rápido y seguro que un rollback con migración.

## Qué salió mal

- Nadie vio el cambio de puerto: el diff de configuración no aparecía en el PR.
- Teníamos alerta de errores, pero no de conexiones abiertas.

## Acciones

Responsable de todas: Pablo Herrero.

| Acción | Fecha | Estado |
|---|---|---|
| Comprobación en CI que falla si `DATABASE_URL` no apunta a PgBouncer | 27 de marzo de 2026 | Hecha |
| Alerta cuando las conexiones superen el 80 % del máximo | 3 de abril de 2026 | Hecha |
| Mostrar el diff de variables de ECS en cada PR | 17 de abril de 2026 | Hecha |
| Añadir las conexiones a la base de datos a las métricas del canario | 30 de abril de 2026 | Hecha |
