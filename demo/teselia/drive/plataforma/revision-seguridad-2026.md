+++
title = "Revisión de seguridad anual 2026"
access = ["plataforma"]
format = "pdf"
+++

# Revisión de seguridad anual 2026

Informe final. Responsable: Nuria Gil. Periodo revisado: del 2 al 20 de noviembre de 2026. Prueba de intrusión externa: Hexágono Ciberseguridad, del 16 al 18 de noviembre. Fecha del informe: 4 de diciembre de 2026; estados actualizados a 10 de diciembre.

## Alcance

Turnos (web, API /api/v2 y app móvil), la cuenta de AWS de producción, el pipeline de CI y los accesos a las herramientas internas. Los portátiles quedan fuera porque se revisaron en junio.

## Resumen

Once hallazgos: ninguno crítico, 2 altos, 5 medios y 4 bajos. Están corregidos 7, en curso 3 y hay 1 con el riesgo aceptado. En 2025 fueron 15 hallazgos, 4 de ellos altos.

## Hallazgos

| N.º | Hallazgo | Severidad | Estado |
|---|---|---|---|
| 1 | El 34 % de las cuentas de administrador de clínica no tiene activada la verificación en dos pasos | Alta | En curso: propuesta a Producto para hacerla obligatoria en cuentas de administrador |
| 2 | El inicio de sesión de la API no limitaba los intentos por IP | Alta | Corregido el 24 de noviembre: 10 intentos por minuto |
| 3 | Siete claves de acceso de IAM con más de 90 días sin rotar | Media | En curso: quedan dos, de integraciones antiguas |
| 4 | Certificados de ACM sin alerta de caducidad (origen del INC-2026-11) | Media | Corregido |
| 5 | Los registros de CloudWatch guardaban los teléfonos de pacientes completos | Media | Corregido: solo se ven los 3 últimos dígitos |
| 6 | El rol de despliegue de CI tiene permisos de administrador en AWS | Media | En curso: rol con permisos mínimos el 15 de enero de 2027 |
| 7 | Los enlaces de descarga de exportaciones CSV de pacientes duraban 7 días | Media | Corregido: caducan a los 15 minutos |
| 8 | Falta la cabecera Content-Security-Policy en la web | Baja | Corregido |
| 9 | Dos dependencias de Python con vulnerabilidades conocidas de severidad baja | Baja | Corregido |
| 10 | El bucket de copias de seguridad no tiene bloqueo de objetos | Baja | Riesgo aceptado por Lucía Ferrer hasta la revisión de 2027 |
| 11 | Tres antiguos colaboradores externos seguían en la organización de GitHub, sin acceso a repositorios | Baja | Corregido |

## Valoración

La API y la gestión de datos de pacientes han mejorado respecto a 2025: Hexágono no consiguió acceder a datos de otra clínica en ninguno de sus 38 casos de prueba de aislamiento entre clínicas. Los dos hallazgos altos son de autenticación, y el primero depende de una decisión de producto, no técnica.

## Próximos pasos

- Seguimiento mensual de los hallazgos en curso en la reunión de Plataforma.
- Repetir la prueba de intrusión en noviembre de 2027 con el pago al reservar ya en producción.
