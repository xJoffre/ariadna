# Verificación en dos pasos y recuperación de cuenta

## Cómo funciona

La verificación en dos pasos es opcional para las clínicas. Se activa en **Mi perfil > Seguridad** con una app de autenticación (Google Authenticator, Microsoft Authenticator, 1Password o similar). No ofrecemos códigos por SMS como segundo paso.

Al activarla, Turnos genera 10 códigos de recuperación de un solo uso. Insiste a la clínica en que los guarde fuera del móvil.

Un administrador puede hacerla obligatoria para todos los usuarios de su clínica en **Ajustes > Seguridad**. Quien no la tenga configurada tendrá que hacerlo la próxima vez que inicie sesión.

Después de 5 intentos fallidos de contraseña, el usuario queda bloqueado 15 minutos. Soporte no puede desbloquearlo antes; hay que esperar.

En el plan Red con inicio de sesión de Google, la verificación en dos pasos la aplica Google y la de Turnos no se usa (ver `sso-google-plan-red.md`).

## Recuperación de cuenta

**El usuario ha perdido el móvil y los códigos, y hay otro administrador en la clínica.** Ese administrador entra en **Ajustes > Usuarios**, abre el usuario y pulsa «Restablecer verificación». Es lo más rápido y no pasa por soporte.

**Es el único administrador.** Lo tramita N2:

1. La petición tiene que llegar desde el correo de la cuenta.
2. La persona debe decirnos los últimos 4 dígitos de la tarjeta con la que se paga Turnos y el importe exacto de la última factura.
3. N2 programa el restablecimiento desde la consola interna. Se hace efectivo a las 24 horas, y mientras tanto Turnos avisa por correo al usuario. Si no lo pidió él, puede cancelarlo con el enlace del aviso.

Nunca restablecemos la verificación en dos pasos por teléfono, tampoco en el teléfono 24 horas del plan Red, aunque la persona parezca tener mucha prisa. Es el engaño más habitual para robar una cuenta.

Después de cualquier recuperación, recomienda al cliente que nombre un segundo administrador.
