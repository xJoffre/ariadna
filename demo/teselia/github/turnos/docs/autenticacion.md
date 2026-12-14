# Autenticación

Cómo entran en Turnos los usuarios de las clínicas, los pacientes y el personal de Teselia. Código en `apps/accounts`. La parte de cara al cliente (configuración, recuperación de cuentas) está en los artículos del repo `soporte`; aquí va lo técnico.

## Usuarios de clínicas

- Contraseñas con Argon2 y un mínimo de 12 caracteres. Se rechazan las que están en la lista de contraseñas filtradas que acompaña a cada versión.
- 5 intentos fallidos seguidos bloquean la cuenta 15 minutos. El contador está en Redis por usuario, no por IP, para que cambiar de red no sirva para esquivarlo. No hay forma de desbloquear antes, tampoco desde la consola interna.
- La sesión dura como máximo 12 horas. Las sesiones se guardan en la base de datos, así que desactivar un usuario las borra al momento.

## Verificación en dos pasos

Opcional para las clínicas, con códigos TOTP (django-otp). No ofrecemos SMS como segundo factor. Al activarla se generan 10 códigos de recuperación que guardamos con hash, igual que las contraseñas. El administrador puede hacerla obligatoria para toda la clínica; quien no la tenga tendrá que configurarla en su siguiente inicio de sesión.

El restablecimiento que hace soporte N2 cuando el único administrador lo ha perdido todo no es inmediato: la consola interna lo programa para 24 horas después y avisa por correo al usuario.

## SSO con Google (plan Red)

- OpenID Connect con Google. Aceptamos el token solo si el claim `hd` (dominio de Google Workspace) coincide con uno de los dominios verificados de la clínica. No basta con mirar cómo termina el correo.
- Los dominios se verifican con un registro TXT que se vuelve a comprobar cada día.
- Con SSO activo, la verificación en dos pasos la aplica Google y la de Turnos no se pide.
- Problema conocido: un usuario suspendido en Google conserva su sesión abierta hasta que caduca. Está en un issue abierto.

## Pacientes

Los pacientes entran en la app con su móvil y un código de 6 cifras por SMS. La API les da un token de acceso de 15 minutos y un token de refresco de 30 días que cambia cada vez que se usa. Si alguien reutiliza un token de refresco ya gastado, se revocan todos los del paciente: es señal de que se ha copiado.

## Personal de Teselia

La consola interna (`/staff/`) exige una llave de seguridad física (WebAuthn) como segundo factor, sin excepciones. Cada vez que alguien de Teselia abre la ficha de un paciente desde la consola queda registrado quién, cuándo y el motivo, que es obligatorio escribir. Ese registro se conserva 2 años.
