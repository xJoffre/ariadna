+++
title = "Un usuario suspendido en Google Workspace mantiene su sesión en Turnos"
labels = ["bug", "seguridad"]
state = "open"
+++

Con el SSO de Google del plan Red, solo comprobamos la identidad al iniciar sesión. Si la clínica suspende a un usuario en su Google Workspace, por ejemplo porque ha dejado la empresa, su sesión en Turnos sigue abierta hasta que caduca, hasta 12 horas.

Lo detectó Nuria Gil revisando el SSO. Hoy la única forma de cortarlo es que un administrador de la clínica desactive también al usuario en Turnos, que borra sus sesiones al momento. Casi ninguna clínica lo hace, porque espera que baste con Google.

**Propuesta:**

- Volver a validar cada hora las sesiones abiertas con SSO, renovando el token de Google en segundo plano.
- Si Google lo rechaza, cerrar la sesión y registrar el motivo `sso_revoked`.
- Mientras tanto, añadir al artículo de soporte sobre SSO que hay que desactivar también al usuario en Turnos.

Prioridad media: hace falta que alguien con acceso ya concedido siga dentro, y el plazo máximo es de 12 horas.
