# Macros de respuesta en Zendesk

Las macros son respuestas preparadas que además cambian campos del ticket (etiquetas, grupo, estado). Ahora mismo hay 31 macros activas. Las mantiene Clara Vidal.

## Nombres

Todas siguen el formato `Área · Situación`, por ejemplo «SMS · Diagnóstico inicial». Así se encuentran escribiendo el área en el buscador de macros. Las versiones en portugués terminan en «(PT)».

## Las más usadas

| Macro | Cuándo usarla | Qué cambia en el ticket |
| --- | --- | --- |
| Acceso · Restablecer contraseña | El usuario no recuerda la contraseña. | Etiqueta `acceso`, estado Resuelto. |
| SMS · Diagnóstico inicial | Un paciente no recibe recordatorios. Pide móvil, fecha y hora de la cita. | Etiqueta `sms`, estado Pendiente. |
| Calendario · Reconectar Google | La sincronización ha dejado de funcionar. | Etiqueta `calendario`. |
| Facturación · Copia de factura | Piden una factura antigua. | Etiqueta `facturacion`, estado Resuelto. |
| RGPD · Acuse de recibo | Llega una solicitud de acceso o borrado. | Etiqueta `rgpd`, prioridad Alta, grupo N2. |
| Escalado · En espera de ingeniería | Se ha abierto un issue en el repo soporte. | Estado En espera, rellena el campo «Issue». |
| Baja · Ofrecer llamada | Una clínica pide la baja. | Etiqueta `baja`, asigna a éxito de clientes. |

## Normas de uso

- Lee el ticket entero antes de aplicar una macro. Si la macro no responde a lo que pregunta el cliente, no la uses.
- Personaliza siempre la primera línea con el nombre de la persona y algo de su mensaje. Una respuesta que se nota enlatada baja la valoración del ticket.
- Las macros nunca enlazan documentos internos ni este repo. Si necesitas explicar algo de un artículo, cópialo con tus palabras.

## Crear o cambiar una macro

Propón la macro en #clinicas con el texto completo y cuándo se usaría. Clara la revisa y la crea; los agentes de N1 no tienen permiso para editar macros.

Cada trimestre (marzo, junio, septiembre y diciembre) Clara revisa las estadísticas de uso. Las macros que no se han usado en 6 meses se archivan, y las que se aplican pero casi siempre se editan mucho antes de enviar se reescriben.
