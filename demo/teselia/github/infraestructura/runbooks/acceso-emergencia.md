# Acceso de emergencia («break glass»)

Responsable: Nuria Gil.

Este documento explica el procedimiento. No contiene, ni contendrá nunca, contraseñas, claves de acceso ni códigos de verificación. Si alguna vez ves uno aquí, avisa a Nuria Gil.

## Cuándo se usa

Solo cuando el acceso normal a AWS (IAM Identity Center con inicio de sesión único) no funciona y hay un P1 en curso. Por ejemplo: el proveedor de identidad está caído, o un cambio de IAM nos ha dejado a todos sin permisos. Nunca para saltarse una aprobación ni por comodidad.

Para dar acceso temporal a alguien que no es de Plataforma se sigue `accesos.md`, no este procedimiento.

## En qué consiste

Hay un usuario de IAM en la cuenta de producción, `emergencia-plataforma`, con permisos de administrador.

- Su contraseña está partida en dos mitades, guardadas en dos bóvedas distintas del gestor de contraseñas corporativo. La bóveda A la pueden abrir Marta Ruiz y Lucía Ferrer; la bóveda B, Nuria Gil y Pablo Herrero.
- El segundo factor es una llave de seguridad física. Hay dos: una en la caja fuerte de la oficina de la calle Colón 12 y otra en poder de Lucía Ferrer.

Ninguna persona puede entrar sola: hacen falta siempre dos, una por cada bóveda.

## Procedimiento

1. Declara el P1 en #incidentes y escribe que vais a usar el acceso de emergencia y por qué.
2. Las dos personas se conectan a la misma videollamada y siguen en ella durante toda la sesión.
3. Iniciad sesión, haced solo lo imprescindible para recuperar el acceso normal o el servicio y apuntad cada acción en el hilo del incidente.
4. Cerrad sesión en cuanto vuelva el acceso normal.

Cada inicio de sesión de `emergencia-plataforma` lanza una alerta al servicio Seguridad de PagerDuty y un aviso en #accesos. Si no hay un P1 declarado, Nuria Gil lo trata como una intrusión.

## Después

- En las 24 horas siguientes, Nuria Gil cambia la contraseña (dos mitades nuevas) y revisa en CloudTrail todo lo que se hizo con el usuario.
- La llave física vuelve a la caja fuerte y se comprueba que funciona.
- El postmortem del incidente incluye un apartado sobre el uso del acceso de emergencia.

## Simulacro

Una vez por semestre, Nuria Gil y una persona de la bóveda A comprueban que las dos mitades y las llaves funcionan, sin hacer ningún cambio en la cuenta. El próximo es en marzo de 2027.
