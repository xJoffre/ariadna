# Recordatorios por WhatsApp: diseño

Estado: en piloto detrás del flag `recordatorios_whatsapp` (ver [feature flags](feature-flags.md)); disponible para todas las clínicas antes del 31 de marzo de 2027. Producto: Elena Roca. Infraestructura: Hugo Camps. Por qué Meta Cloud API y no un intermediario: [ADR 0005](adr/0005-whatsapp-meta-cloud-api.md). La cola, la reserva de envíos y los reintentos son los de [recordatorios](recordatorios.md).

## Números y plantillas

- Teselia tiene dos números de WhatsApp Business, uno español y otro portugués, con el nombre visible «Turnos Recordatorios». Las clínicas no tienen número propio: su nombre va dentro del mensaje.
- Fuera de una conversación abierta por el paciente, WhatsApp solo deja enviar plantillas aprobadas por Meta. Usamos una de categoría utilidad, `recordatorio_cita_v1`, en `es_ES` y `pt_PT`, con la clínica, la fecha, la hora y la sede como variables y dos botones de respuesta rápida: «Confirmar» y «Cancelar».
- A diferencia del SMS, la clínica no puede editar el texto. Cambiar la redacción supone una plantilla nueva (`recordatorio_cita_v2`) que Meta tiene que aprobar.
- Los pacientes con idioma catalán o euskera reciben la plantilla en castellano.

## Quién lo recibe

Solo los pacientes con consentimiento, es decir, con `patients.whatsapp_opt_in_at` relleno. Se recoge en recepción o desde la página del enlace del SMS («Prefiero recibir los avisos por WhatsApp»). Con consentimiento, WhatsApp sustituye al SMS; el correo no cambia.

## Envío y respaldo

1. `send_reminder` con canal `whatsapp` reserva el envío en `reminder_sends` y llama a la API.
2. Si en 15 minutos no ha llegado el estado `delivered`, o llega `failed`, se encola el mismo recordatorio por SMS. La reserva es por canal, así que no choca, y el SMS respeta la franja sin envíos de 22:00 a 8:00.
3. Los botones llegan como mensajes entrantes y hacen lo mismo que el enlace de confirmar o cancelar.
4. Cualquier otro mensaje del paciente recibe una respuesta automática: este número no atiende conversaciones; para cualquier cambio, el enlace o el teléfono de la clínica.

## Acuses

Meta envía los estados (`sent`, `delivered`, `read`, `failed`) al servicio `webhooks/`, que corre como servicio de ECS aparte, `turnos-prod-webhooks`, para que un pico de acuses no afecte a la API pública. Comprueba la firma `X-Hub-Signature-256` con el secreto de la app, responde 200 y deja el acuse en la cola de Celery `acuses_whatsapp`.

Guardamos el estado `read`, pero no se lo enseñamos a la clínica. Saber si el paciente ha leído el mensaje no ayuda a la clínica y sí invita a presionarlo.

## Pendiente antes del lanzamiento

Lo que falta, entre otras cosas la prueba de carga del servicio de webhooks con 10 veces el volumen actual, se sigue en el issue «Recordatorios por WhatsApp para todas las clínicas».
