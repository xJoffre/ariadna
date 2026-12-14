+++
title = "Postmortem INC-2026-09: recordatorios duplicados"
access = ["plataforma"]
+++

# Postmortem INC-2026-09: recordatorios duplicados

**Severidad:** P2. **Fecha:** miércoles 23 de septiembre de 2026. **Duración:** 2 horas, de 17:05 a 19:05. **Redacta:** Pablo Herrero. **Revisa:** Elena Roca.

## Resumen

1.200 pacientes recibieron el mismo recordatorio dos o tres veces. Un corte breve de Redis hizo que Celery volviera a entregar tareas de envío que ya se habían ejecutado, y la tarea `send_reminder` no comprobaba si el recordatorio había salido antes.

## Cronología

- 17:02: ElastiCache aplica un mantenimiento y el nodo principal de Redis conmuta. Los workers pierden la conexión unos 40 segundos.
- 17:05: Celery vuelve a entregar las tareas en curso que no habían confirmado (`acks_late` activo). Muchas ya habían llamado a Mensajia.
- 17:20: primeros tickets de clínicas: «a mis pacientes les llega el SMS repetido».
- 17:34: Sergio Navarro, de guardia, declara P2 y pausa la cola de recordatorios.
- 18:15: se identifican los duplicados cruzando nuestros envíos con los identificadores de Mensajia.
- 19:05: se reanuda la cola con un filtro temporal que descarta las citas ya notificadas. Fin del incidente.

## Causa raíz

La tarea de envío no era idempotente: si se ejecutaba dos veces, enviaba dos veces. El reintento de Celery hizo lo que tenía configurado; faltaba una comprobación previa al envío. Además, la ventana de mantenimiento de ElastiCache seguía en el valor que asignó AWS al crear el clúster, en plena tarde de un día laborable.

## Impacto

- 1.200 pacientes de 74 clínicas recibieron recordatorios repetidos: 1.540 SMS de más.
- 23 tickets en Zendesk. Varias clínicas pensaron que la hora de la cita había cambiado.
- Los recordatorios pendientes durante la pausa salieron con hasta dos horas de retraso.

## Qué salió bien

- Pausar la cola cortó los duplicados al momento.
- Los identificadores de Mensajia permitieron reconstruir qué se había enviado y a quién.

## Qué salió mal

- Nadie sabía que había una ventana de mantenimiento en horario de trabajo.
- Tardamos 29 minutos en relacionar los tickets con el corte de Redis.

## Acciones

1. Registro de envíos con restricción única por cita, canal y tipo de recordatorio; la tarea lo consulta antes de enviar. Responsable: Javier Ortega, que ya implementó las claves de idempotencia de los pagos con Stripe. Fecha: 9 de octubre de 2026. Hecha.
2. Mover la ventana de mantenimiento de ElastiCache al domingo de 4:00 a 5:00. Responsable: Hugo Camps. Fecha: 25 de septiembre de 2026. Hecha.
3. Alerta si un paciente recibe más de un recordatorio de la misma cita en 24 horas. Responsable: Pablo Herrero. Fecha: 16 de octubre de 2026. Hecha.
4. Plantilla de aviso a clínicas para incidentes de recordatorios. Responsable: Elena Roca. Fecha: 2 de octubre de 2026. Hecha.
