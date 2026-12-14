# ADR 0005: WhatsApp con Meta Cloud API, sin intermediario

- Fecha: 2 de octubre de 2026.
- Autores: Elena Roca y Hugo Camps. Aprueban: Diego Salas y Marta Ruiz.
- Estado: aceptada.

## Contexto

Los recordatorios por WhatsApp son uno de los objetivos de 2027 y tienen que estar en el primer trimestre. Hay dos maneras de enviarlos: llamar directamente a la API de Meta (Cloud API) o hacerlo a través de un proveedor de soluciones de negocio, que revende el acceso con su propia API. Valoramos Twilio y 360dialog.

## Decisión

Meta Cloud API directamente, con una cuenta de WhatsApp Business a nombre de Teselia.

Motivos:

- **Coste.** Los intermediarios cobran un recargo por mensaje sobre la tarifa de Meta. Con cientos de miles de recordatorios al mes, ese recargo pesa más que el trabajo de integrarnos nosotros.
- **Datos de pacientes.** Un encargado del tratamiento menos: solo Meta Platforms Ireland. Nuria Gil revisó sus condiciones de tratamiento de datos el 28 de septiembre y no puso objeciones.
- **Novedades.** Las funciones nuevas de la API llegan antes a Cloud API que a los intermediarios.

## Consecuencias

- Hacemos nosotros lo que haría un intermediario: verificar la empresa ante Meta, conseguir la aprobación de las plantillas y vigilar la calificación de calidad de los números. Si baja, Meta limita cuántos mensajes podemos enviar al día.
- El token de acceso es un token de usuario del sistema, guardado en Secrets Manager como `prod/turnos/meta`. Antes del lanzamiento hay que añadirlo al calendario de `rotacion-secretos.md` del repo `infraestructura`.
- La versión de la Graph API se fija en `WHATSAPP_GRAPH_VERSION` y se revisa cada enero, porque Meta retira las versiones antiguas.
- No hay un segundo proveedor de WhatsApp. Si Meta falla, el respaldo es el SMS.
- Hay que recibir los acuses de entrega por webhook.

## Actualización del 15 de octubre de 2026

En la reunión de Plataforma se decidió recibir esos webhooks en un servicio aparte, `webhooks/`, con su propio autoescalado, para que un pico de acuses no afecte a la API pública. El diseño completo está en [recordatorios por WhatsApp](../recordatorios-whatsapp.md).
