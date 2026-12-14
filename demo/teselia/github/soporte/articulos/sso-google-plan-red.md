# Inicio de sesión con Google (SSO) en el plan Red

Solo está disponible en el plan Red y solo para clínicas que usan Google Workspace con su propio dominio. Lo configura N2 junto con un administrador de la clínica que tenga acceso al DNS del dominio.

## Configuración

1. El administrador entra en **Ajustes > Seguridad > Inicio de sesión con Google** y escribe el dominio de la clínica.
2. Turnos muestra un registro TXT que empieza por `turnos-verificacion=`. La clínica lo añade en el DNS de su dominio. Turnos lo comprueba solo; suele tardar menos de una hora, aunque algunos proveedores de DNS tardan más.
3. Con el dominio verificado, el administrador pulsa «Activar».

Desde ese momento empieza un periodo de transición de 14 días en el que los usuarios del dominio pueden entrar con Google o con su contraseña. Pasado ese plazo, la contraseña de Turnos queda desactivada para ellos y solo pueden entrar con Google.

Los usuarios con correo de otro dominio, por ejemplo una gestoría externa con rol Solo lectura, siguen entrando con contraseña.

## Dominios secundarios

Si la clínica tiene varios dominios en Workspace (uno por sede, por ejemplo), cada uno se añade en la misma pantalla y necesita su propio registro TXT. Un usuario cuyo dominio no está añadido ve el mensaje «Dominio no autorizado para esta clínica».

## Bajas de empleados

Cuando la clínica suspende a alguien en Google, esa persona ya no puede iniciar sesión en Turnos. Pero las sesiones abiertas duran hasta 12 horas. Si la baja es delicada, recomienda desactivar también el usuario en Turnos, que cierra sus sesiones al momento.

## Problemas frecuentes

- **«Dominio no verificado»** después de haberlo verificado: alguien ha borrado o cambiado el registro TXT en el DNS. Turnos lo revisa cada día.
- **El usuario entra con una cuenta personal de Gmail**: no está permitido. Tiene que elegir la cuenta del dominio de la clínica en el selector de Google.
- **La clínica quiere volver a contraseñas**: se desactiva en la misma pantalla y cada usuario recibe un correo para crear contraseña nueva.
