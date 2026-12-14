+++
title = "Postmortem INC-2026-12: informes de ocupación lentos"
access = ["plataforma"]
+++

# Postmortem INC-2026-12: informes de ocupación lentos

Severidad P3. Los P3 no necesitan postmortem, pero Marta Ruiz lo pidió porque la carga extra cayó sobre la base de datos principal, y eso sí podía acabar en un P1.

- Detectado: martes 1 de diciembre de 2026, 11:20
- Resuelto: miércoles 2 de diciembre de 2026, 12:30
- Redacta: Pablo Herrero

## Qué pasó

Desde el 26 de noviembre los informes de ocupación tardaban más de 40 segundos en cargar. Raúl Domínguez avisó en #incidentes de que Red Fisio Levante, que saca un informe por cada una de sus 9 sedes, esperaba 52 segundos por cada uno o directamente recibía un error.

## Cronología

- 26 de noviembre, 10:40: se despliega la refactorización del módulo de agenda. Las consultas de ocupación pasan a un servicio nuevo dentro de la app `scheduling`.
- 26 al 30 de noviembre: la CPU de la base principal sube del 35 % al 78 % en horario de oficina. La alerta está en el 85 % y no salta.
- 1 de diciembre, 11:20: aviso de Raúl. Se abre un P3.
- 1 de diciembre, 15:00: Pablo ve en `pg_stat_statements` que las consultas de ocupación se ejecutan en la principal.
- 2 de diciembre, 12:30: se despliega la corrección. Los informes vuelven a tardar unos 3 segundos.

## Causa raíz

Nuestro router de base de datos solo manda a la réplica las consultas de los modelos de la app `reports`. Al mover las consultas a `scheduling`, empezaron a ir a la principal. Ningún test comprobaba a qué base va cada consulta de informes.

## Impacto

- Informes de ocupación de más de 40 segundos durante seis días; los que pasaban de 60 segundos daban error por tiempo de espera.
- 17 tickets en Zendesk, casi todos de clínicas del plan Red.
- Más latencia en toda la API en horas punta, aunque sin errores.

## Qué salió bien y qué salió mal

Bien: con `pg_stat_statements` la causa apareció en minutos en cuanto alguien miró. Mal: tardamos cinco días en enterarnos, y nos avisó un cliente, no una alerta.

## Acciones

| Acción | Responsable | Fecha |
|---|---|---|
| Decorador `@read_replica` en el código de informes, para no depender de en qué app vive cada consulta | Pablo Herrero | 18 de diciembre de 2026 |
| Test que falla si una vista de informes consulta la base principal | Tomás Vidal | 18 de diciembre de 2026 |
| Alerta de CPU de la principal al 65 % sostenido durante 1 hora | Hugo Camps | 8 de enero de 2027 |
| `statement_timeout` de 30 segundos para el usuario de base de datos de informes | Pablo Herrero | 15 de enero de 2027 |
