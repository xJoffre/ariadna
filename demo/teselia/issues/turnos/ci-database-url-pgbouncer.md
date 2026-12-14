+++
title = "El CI debe fallar si DATABASE_URL no apunta a PgBouncer"
labels = ["deuda-tecnica"]
state = "closed"
+++

Acción de INC-2026-03 (14 de marzo, P1, 47 minutos). El despliegue que quitó el pool de PgBouncer dejó la aplicación conectándose directamente a PostgreSQL, y en minutos se agotaron las conexiones. El cambio estaba en una definición de tarea de `deploy/` y nadie lo vio en la revisión.

Propuesta: un paso del CI que lea las definiciones de tarea de ECS de `deploy/` y falle si el host de `DATABASE_URL` no es el de PgBouncer en algún servicio (web, worker, beat).

Excepción a respetar: `MIGRATIONS_DATABASE_URL` va directa a PostgreSQL a propósito, como explica migraciones-sin-parada.

— Pablo

**Resuelto el 27 de marzo.** El script `deploy/check_db_urls.py` corre en el job `deploy-lint`. En su primera ejecución encontró una definición de staging olvidada que también iba directa a la base; se corrigió en el mismo pull request. Cerrado.
