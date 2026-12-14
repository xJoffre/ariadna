+++
title = "Prueba de restauración trimestral: T4 2026"
labels = ["infra"]
state = "closed"
+++

Prueba de restauración del cuarto trimestre siguiendo `restaurar-copia.md`.

- Instante restaurado: 14 de octubre de 2026 a las 23:00 UTC, en la instancia `turnos-restore-20261015`.
- Tamaño de la base: 212 GB. Tiempo hasta tener la instancia disponible: 41 minutos.
- Recuento de citas, pacientes y recordatorios comparado con producción a esa hora: coinciden.

Problema encontrado: la instancia arrancó con el grupo de parámetros por defecto, sin `pg_stat_statements` cargado, y una de las consultas de informes falló. Hay que añadir el grupo de parámetros al comando del runbook.

— Pablo

**Resuelto.** El comando de `restaurar-copia.md` ya incluye `--db-parameter-group-name turnos-prod-pg16` y el aviso de qué pasa si se omite. La instancia de prueba se borró el 16 de octubre. La próxima prueba es en enero de 2027 y también la hace Pablo.
