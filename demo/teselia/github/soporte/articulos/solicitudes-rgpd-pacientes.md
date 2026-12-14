# Solicitudes RGPD de pacientes: acceso y borrado

Las clínicas son responsables de los datos de sus pacientes y Teselia es encargada del tratamiento. Aun así, las solicitudes de acceso y de borrado que llegan a soporte las tramita N2 de principio a fin, con un plazo máximo de 30 días desde que se reciben.

## Procedimiento

1. **Registra la solicitud el mismo día** en la hoja «Registro RGPD» del equipo Clínicas. Cada solicitud lleva un código `RGPD-AAAA-NNN`, la fecha de entrada y la fecha límite (entrada más 30 días).
2. **Si el paciente nos escribe directamente**, respóndele con el acuse de recibo de la plantilla y avisa a la clínica en un máximo de 2 días laborables. La clínica tiene que confirmar por escrito que quiere que respondamos nosotros.
3. **Identidad.** La solicitud debe llegar desde el correo o el móvil que constan en la ficha. Si no es así, la clínica verifica la identidad en persona. Soporte nunca pide fotos del DNI.
4. **Acceso.** Genera la exportación desde la consola interna, en **Pacientes > Exportar datos RGPD**. Sale un PDF legible y un JSON. Se entrega con un enlace de descarga que caduca a los 7 días.
5. **Borrado.** Se eliminan los datos identificativos y de contacto, y las citas pasadas quedan anonimizadas para que los informes de la clínica cuadren. Si la ficha tiene notas clínicas, la clínica decide si debe conservarlas: la Ley 41/2002 obliga a guardar la historia clínica al menos 5 años. Esa decisión no la toma soporte.
6. **Cierra el registro** con la fecha de respuesta y el enlace al ticket de Zendesk.

Si algo impide cumplir el plazo, escala con la etiqueta `rgpd` y la fecha límite en la primera línea del issue.

## Plantilla de acuse de recibo

> Hola, {nombre}:
>
> Hemos recibido tu solicitud de {acceso / supresión} de tus datos personales tratados en Turnos por {clínica}. Queda registrada con el código {código} el {fecha de entrada}.
>
> Te responderemos como máximo el {fecha límite}. Si necesitamos comprobar tu identidad, te lo pediremos a través de {clínica}.
>
> Un saludo,
> Equipo de soporte de Teselia

La misma plantilla está en Zendesk como macro «RGPD · Acuse de recibo», también en portugués.
