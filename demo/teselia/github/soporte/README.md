# Soporte

Este repositorio es la base de conocimiento del equipo de soporte de Turnos y la puerta de entrada de los escalados a ingeniería. Lo usan Clínicas (soporte, éxito de clientes y ventas) y Plataforma y Producto.

## Qué hay aquí

- `soporte.md`: horario de atención y tiempos de primera respuesta por plan.
- `articulos/`: un artículo por tema. Si respondes dos veces la misma pregunta y no hay artículo, escríbelo.
- Los issues de este repo: cada issue es un escalado a ingeniería.

## Niveles de soporte

- **N1** (Marcos Peña y el resto del turno): dudas de uso, contraseñas, configuración básica de recordatorios y facturas. Trabaja desde Zendesk con las macros. Pasa el ticket a N2 cuando no puede cerrarlo con una macro o después de dos respuestas al cliente sin resolverlo.
- **N2** (Clara Vidal): integraciones de calendario, importaciones, diagnóstico de envíos de SMS, recuperación de cuentas y solicitudes RGPD. Es el único nivel que escala a ingeniería.
- **N3** (Producto y Plataforma): fallos de Turnos, datos incoherentes y todo lo que obligue a tocar código o producción.

## Cómo escalar a ingeniería

1. Reproduce el problema en la cuenta de pruebas `demo-soporte`, o deja escrito que no se reproduce y por qué crees que es un fallo.
2. Abre un issue en este repo con la etiqueta `escalado` y la del área: `sms`, `calendario`, `facturacion`, `rgpd`, `app-movil`, `importacion`, `autenticacion`, `informes` o `portugal`. Sigue la estructura de `articulos/como-escribir-un-buen-escalado.md`.
3. Enlaza el ticket de Zendesk en el issue y pon el ticket en estado «En espera de ingeniería» con la macro del mismo nombre.
4. Si la clínica no puede trabajar (no carga la agenda, no se pueden crear citas, no sale ningún recordatorio), añade la etiqueta `bloqueante` y avisa en #incidentes. Si afecta a varios clientes ya no es un escalado sino un incidente: sigue el runbook de incidentes del repo `infraestructura`.

Producto revisa los issues nuevos en el triaje diario de las 9:30. Cuando acepta uno le pone la etiqueta `n3` y una persona asignada. Los issues con `bloqueante` se miran en menos de 2 horas laborables, sin esperar al triaje.

## Después del arreglo

Cuando ingeniería cierra el issue, N2 comprueba la solución con la clínica y cierra el ticket de Zendesk. Si el cliente vuelve a tener el mismo fallo, se reabre el issue original en lugar de abrir otro, para no perder el historial.

## Datos de pacientes

Nunca pegues en un issue nombres, teléfonos ni notas clínicas de pacientes. Usa los identificadores internos: `pac_...` para pacientes, `cli_...` para clínicas y `env_...` para envíos de recordatorios. Este repo lo ve más gente que Zendesk.
