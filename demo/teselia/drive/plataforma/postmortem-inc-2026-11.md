+++
title = "Postmortem INC-2026-11: certificado TLS caducado en la API"
access = ["plataforma"]
+++

# Postmortem INC-2026-11: certificado TLS caducado en la API

P1 · 5 de noviembre de 2026 · 18 minutos · Redacta Nuria Gil · Acciones revisadas en la reunión de Plataforma del 12 de noviembre

## Resumen

El certificado TLS de api.turnos.example caducó a las 08:02. La web y la app móvil dejaron de funcionar, porque las dos usan la API. AWS llevaba desde septiembre sin poder renovarlo: al migrar el DNS se perdió el registro con el que AWS Certificate Manager (ACM) valida el dominio.

## Cronología

- 9 de septiembre: se migra la zona DNS de turnos.example a Route 53. Se copian los registros de la aplicación, pero no el CNAME de validación de ACM.
- Septiembre y octubre: ACM intenta renovar y falla. Los avisos van a aws-root@teselia.example, un alias sin destinatarios desde 2024.
- 5 de noviembre, 08:02: caduca el certificado. Navegadores y app rechazan la conexión.
- 08:04: salta el monitor sintético en PagerDuty. Pablo Herrero, de guardia, confirma a las 08:06.
- 08:09: Nuria Gil ve la fecha de caducidad y da con la causa.
- 08:12: se pide un certificado nuevo en ACM con validación DNS en Route 53.
- 08:18: ACM emite el certificado y se cambia en el balanceador.
- 08:20: la API responde con normalidad. Fin del incidente.

## Causa raíz

La renovación automática dependía de un registro DNS que nadie sabía que existía. La migración se hizo con una lista de registros sacada a mano, y los avisos de AWS iban a un buzón que no leía nadie.

## Impacto

- Unas 14.000 peticiones fallidas en 18 minutos, justo cuando abren las clínicas.
- 41 tickets en Zendesk y 6 llamadas al teléfono 24 h del plan Red.
- Los recordatorios no se vieron afectados: los workers no pasan por el dominio público.

## Qué salió bien

- Detección en 2 minutos y causa clara en 7.
- Pedir un certificado nuevo fue más rápido que intentar reparar la validación del antiguo.

## Qué salió mal

- Ocho semanas de avisos sin leer.
- No teníamos inventario de certificados ni de sus registros de validación.

## Acciones

| Acción | Responsable | Fecha |
|---|---|---|
| Redirigir aws-root@teselia.example a #plataforma y a Marta Ruiz | Marta Ruiz | 6 de noviembre de 2026 |
| Alerta en PagerDuty cuando a un certificado le queden menos de 21 días | Nuria Gil | 13 de noviembre de 2026 |
| Lista de comprobación para cambios de DNS, obligatoria en el PR | Hugo Camps | 27 de noviembre de 2026 |
| Gestionar en Terraform todos los certificados de ACM y sus CNAME de validación | Sergio Navarro | 11 de diciembre de 2026 |
