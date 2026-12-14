# Réplica de lectura con retraso

Responsable: Pablo Herrero.

La réplica `turnos-prod-replica` sirve los informes de ocupación, las exportaciones a CSV y las consultas de análisis. Si se queda atrás, los informes muestran datos viejos, pero las citas, los pagos y los recordatorios no se ven afectados porque solo usan la principal.

## Umbrales

| Retraso (`ReplicaLag`) | Qué pasa |
|---|---|
| Más de 120 s durante 5 minutos | Alarma p3, aviso en #plataforma |
| Más de 15 minutos | Alarma p2 en PagerDuty |
| Menos de 60 s | Se considera recuperada |

## Causas habituales

- Mucha escritura de golpe en la principal: una migración que rellena una columna en una tabla grande o una importación masiva de pacientes (CSV, Clinic Cloud o Gesden).
- La réplica es una instancia más pequeña que la principal (db.r6g.large frente a db.r6g.xlarge). Si la escritura se mantiene alta durante horas, no da abasto.
- Consultas muy largas en la réplica que bloquean la aplicación de cambios.

## Qué hacer

1. En CloudWatch, compara `ReplicaLag` con `WriteIOPS` de la principal. Si la escritura se ha disparado, busca en #despliegues o en los logs qué migración o importación está corriendo y pide a quien la lanzó que la pause si puede.
2. En la réplica, mira si hay consultas de más de 10 minutos en `pg_stat_activity` y cancélalas con `pg_cancel_backend(pid)`.
3. Si el retraso pasa de 15 minutos, activa el switch de django-waffle `informes_pausados`. La web enseña a las clínicas el mensaje «Los informes se están actualizando, vuelve a intentarlo en unos minutos» y deja de lanzar consultas a la réplica.
4. Cuando el retraso baje de 60 s, desactiva el switch y avisa en #plataforma.

## Lo que no se hace

No se mandan los informes a la principal «solo un rato» para salir del paso. Eso es justo lo que causó INC-2026-12: los informes tardaban más de 40 segundos y además cargaban la base que atiende las citas. Desde entonces el router de base de datos de Turnos no tiene vuelta atrás a la principal para los informes; la única palanca es pausarlos.

Si la réplica no se recupera en dos horas, consulta con Pablo Herrero si conviene recrearla desde una instantánea.
