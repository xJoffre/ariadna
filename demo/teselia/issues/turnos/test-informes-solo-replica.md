+++
title = "Test que falle si una vista de informes consulta la base principal"
labels = ["deuda-tecnica", "informes"]
state = "open"
+++

Acción del postmortem de INC-2026-12. Responsable: Tomás Vidal. Fecha: 18 de diciembre.

Hoy nada impide que una consulta de informes acabe en la principal; nos enteramos por las clínicas. Queremos que lo pare el CI.

**Propuesta:**

- Una fixture de pytest, `assert_replica_only`, que envuelve la conexión `default` con `connection.execute_wrapper` y hace fallar la prueba ante cualquier consulta.
- Aplicarla a todas las vistas de `apps/reports/views` y a la tarea de exportación CSV.
- Las pruebas usan la base de pruebas con dos alias, como en producción, para que el router se ejercite de verdad.

**Depende de:** el decorador `@read_replica`, que está haciendo Pablo Herrero. Sin él, la fixture marcaría como fallo la corrección provisional del 2 de diciembre.

**Hecho cuando:** el CI falla si se quita `@read_replica` de cualquier función de informes.
