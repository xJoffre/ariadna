# Usuarios y permisos dentro de una clínica

Cada persona que entra en Turnos tiene un usuario propio con un rol. Las cuentas compartidas («recepcion@clinica») funcionan, pero desaconséjalas: no se sabe quién hizo cada cambio.

## Roles

| Rol | Qué puede hacer |
| --- | --- |
| Administrador | Todo: ajustes, usuarios, facturación, informes y agenda. |
| Recepción | Agenda de todos los profesionales de su sede, fichas de pacientes y cobros. No ve notas clínicas ni facturación. |
| Profesional | Su propia agenda, sus pacientes y las notas clínicas de esos pacientes. |
| Solo lectura | Ver la agenda y los informes. Pensado para dirección o gestorías. |

## Lo que más se pregunta

**¿Cuántos usuarios puedo tener?** Ilimitados. El límite del plan (1 profesional en Básico, 10 en Clínica) solo cuenta los usuarios con rol Profesional. Recepción, Administrador y Solo lectura no cuentan. Una persona que es a la vez administradora y atiende pacientes sí cuenta, porque tiene rol Profesional.

**¿Puede alguien tener roles distintos según la sede?** En el plan Red, sí: los roles se asignan por sede. Una persona puede ser Administrador en una sede y Recepción en otra.

**He invitado a alguien y dice que el enlace no funciona.** Las invitaciones caducan a las 72 horas. Reenvíala desde **Ajustes > Usuarios**.

**Un profesional se ha ido de la clínica.** Desactívalo, no lo borres. Un usuario desactivado no puede entrar y deja libre su plaza en el plan, pero conserva el historial de citas a su nombre. Solo se borra si el propio usuario lo pide.

**Recepción ve notas clínicas.** No debería poder. Revisa si esa persona tiene también rol Profesional. Si no lo tiene, es un fallo: escala con la etiqueta `autenticacion` y prioridad alta.

## Recomendación

Cada clínica debería tener al menos dos administradores. Turnos muestra un aviso en el panel si solo hay uno, y con razón: si el único administrador pierde el acceso, la recuperación es más lenta (ver `verificacion-en-dos-pasos-y-recuperacion.md`).
