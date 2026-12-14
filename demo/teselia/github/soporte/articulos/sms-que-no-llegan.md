# SMS que no llegan: diagnóstico

Procedimiento para N2. N1 puede hacer los pasos 1 a 3 antes de pasar el ticket.

## 1. Mira el estado del envío

Abre la cita y ve a **Detalle de la cita > Envíos**. Cada recordatorio tiene uno de estos estados:

- `programado`: todavía no ha llegado la hora.
- `enviado`: el proveedor lo ha aceptado, pero el operador aún no ha confirmado la entrega.
- `entregado`: el operador confirma que llegó al móvil.
- `fallido`: el proveedor lo rechazó; al lado aparece el motivo.
- `sin confirmar`: han pasado 6 horas desde el envío sin confirmación del operador.

Si el estado es `entregado`, el SMS llegó. Pide al paciente que revise los mensajes bloqueados o filtrados como spam del móvil.

## 2. Si no hay ningún envío

- Comprueba que la ficha del paciente tenga un móvil y no solo un fijo.
- Busca la etiqueta «Sin SMS» en la ficha. Aparece cuando el paciente respondió BAJA a un SMS anterior. Soporte no puede quitarla: solo el paciente, respondiendo ALTA al mismo número.
- En los planes Básico y Clínica, mira si la clínica ha llegado a su límite de gasto en **Ajustes > Facturación > Límite de SMS**. Al alcanzarlo, Turnos deja de enviar SMS hasta el mes siguiente y solo manda el correo.

## 3. Si el envío es `fallido`

El motivo más común es un número mal formado. Los móviles españoles son +34 y nueve cifras que empiezan por 6 o 7; los portugueses, +351 y nueve cifras que empiezan por 9. Un fijo da el motivo «número no móvil».

## 4. Si hay muchos `fallido` o `sin confirmar` del mismo operador o país

Mira en el detalle qué proveedor envió el SMS: Mensajia (principal) o Altavoz SMS (respaldo). Desde agosto de 2026 Turnos cambia solo al respaldo cuando Mensajia devuelve errores, pero no cuando Mensajia acepta el mensaje y luego no lo entrega. Si ves un patrón que afecta a varias clínicas, avisa en #incidentes.

## 5. Escalar

Si todo lo anterior está bien y el problema sigue, abre un issue con las etiquetas `escalado` y `sms`. Incluye al menos tres identificadores de envío (`env_...`) y el operador del paciente si lo sabes.
