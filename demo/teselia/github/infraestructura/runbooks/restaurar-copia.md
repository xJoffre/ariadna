# Restaurar una copia de seguridad

Responsable: Pablo Herrero.

Se usa cuando hay pérdida o corrupción de datos (un borrado masivo por error, una migración que estropea una tabla) y en la prueba trimestral. Si lo que falla es la instancia, no hace falta: la principal es Multi-AZ y RDS conmuta sola a la instancia en espera en uno o dos minutos.

## Qué podemos recuperar

Además de la copia completa de cada noche, RDS guarda los registros de transacciones, así que se puede restaurar el estado de cualquier segundo de los últimos 35 días, salvo los 5 minutos más recientes.

## Pasos

1. Declara el incidente en #incidentes y acuerda con quien lleva el mando el instante exacto al que volver, en UTC y justo antes del error.
2. Restaura siempre en una instancia nueva, nunca encima de la de producción. El nombre sigue el formato `turnos-restore-AAAAMMDD`:

   ```
   aws rds restore-db-instance-to-point-in-time \
     --source-db-instance-identifier turnos-prod-db \
     --target-db-instance-identifier turnos-restore-20261211 \
     --restore-time 2026-12-11T09:40:00Z \
     --db-parameter-group-name turnos-prod-pg16 \
     --db-subnet-group-name turnos-prod-datos \
     --vpc-security-group-ids <grupo-de-seguridad-de-restauracion>
   ```

   Sin `--db-parameter-group-name` la instancia arranca con los parámetros por defecto y algunas consultas fallan. Cuenta con al menos una hora hasta que esté disponible.
3. Elige el camino:
   - **Recuperar unas tablas o filas** (lo habitual): exporta con `pg_dump --data-only -t <tabla>` desde la instancia restaurada y, tras revisarlo con Producto, impórtalo en producción dentro de una transacción.
   - **Sustituir la base entera**: solo con la aprobación de Marta Ruiz o de Lucía Ferrer, porque se pierde todo lo escrito después del instante restaurado. El cambio se hace en la configuración de PgBouncer, no en la aplicación.
4. Anota en el hilo del incidente qué se recuperó y cuántas filas.
5. Borra la instancia restaurada en 7 días como máximo. Contiene datos de pacientes y además cuesta dinero.

## Prueba trimestral

La prueba sigue estos mismos pasos con una fecha cualquiera de la semana anterior y termina comparando el número de citas, pacientes y recordatorios con producción. Los resultados de cada prueba se dejan en un issue de este repo.
