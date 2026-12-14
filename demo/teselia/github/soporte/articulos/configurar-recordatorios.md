# Configurar los recordatorios de citas

Guía para N1. Los recordatorios se configuran en **Ajustes > Recordatorios** y solo puede cambiarlos un usuario con rol Administrador de la clínica.

## Antelación

Por defecto, Turnos envía el recordatorio 24 horas antes de la cita. La clínica puede elegir cualquier valor entre 2 y 72 horas, en saltos de una hora.

Además se puede activar un segundo recordatorio con su propia antelación, que siempre tiene que ser menor que la del primero. La combinación más habitual entre nuestros clientes es 48 horas por correo y 3 horas por SMS.

Ojo con los cambios: la nueva antelación se aplica al momento a las citas que se creen a partir de entonces, pero las citas ya existentes se recalculan cada noche a las 3:00. Una cita de mañana puede recibir todavía el aviso con la antelación anterior. Es la causa más frecuente de los tickets del tipo «he cambiado las horas y no me hace caso».

## Plantillas

Cada canal (correo y SMS) tiene su plantilla, en castellano, catalán, euskera y portugués. Se pueden usar estas variables:

- `{paciente}`: nombre de pila del paciente.
- `{fecha}` y `{hora}`: de la cita, en la zona horaria de la sede.
- `{profesional}`: nombre del profesional.
- `{sede}`: nombre y dirección de la sede.
- `{enlace}`: enlace corto para confirmar o cancelar la cita.

## Longitud de los SMS

Un SMS admite 160 caracteres. Si la plantilla, con las variables ya sustituidas, pasa de ese límite, se envía como dos SMS y se cobra doble. El editor muestra un contador calculado con el peor caso (nombre de paciente de 20 caracteres).

Hay una trampa que conviene explicar al cliente: las letras á, í, ó y ú no existen en el alfabeto estándar de los SMS. Una sola de ellas obliga a enviar el mensaje en Unicode y el límite baja a 70 caracteres. La é y la ñ sí están en el alfabeto estándar. Si una clínica se queja de que gasta el doble de SMS de lo previsto, revisa primero las tildes de su plantilla.

## WhatsApp

El canal de WhatsApp llega en el primer trimestre de 2027. Hasta entonces no aparece en esta pantalla; si un cliente lo pide, apúntalo en el ticket con la etiqueta `interes-whatsapp` para que Producto lo avise cuando esté disponible.
