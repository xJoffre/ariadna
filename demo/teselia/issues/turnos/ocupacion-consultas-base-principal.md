+++
title = "Las consultas de ocupación van a la base principal desde la refactorización de agenda"
labels = ["bug", "informes"]
state = "closed"
+++

Relacionado con INC-2026-12 (P3, 1 de diciembre).

En `pg_stat_statements` de la principal aparecen las consultas del informe de ocupación, que deberían ir solo a la réplica. Empezaron el 26 de noviembre, con el despliegue de la refactorización de agenda.

**Causa:** el router de base de datos decide por la app del modelo y solo manda a la réplica lo de `apps/reports`. La refactorización movió las consultas de ocupación a un servicio nuevo dentro de `scheduling`, así que ahora van a `default`.

**Efecto:** informes de más de 40 segundos, errores por tiempo de espera a partir de 60 y la CPU de la principal del 35 % al 78 % en horario de oficina.

— Pablo

---

Corrección provisional desplegada el 2 de diciembre a las 12:30: el servicio de ocupación usa explícitamente `using("replica")`. El informe de Red Fisio Levante vuelve a cargar en unos 3 segundos. La solución de fondo, el decorador `@read_replica` y el test que lo vigila, sigue en sus propios issues. Cerrado.
