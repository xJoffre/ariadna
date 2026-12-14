# Staging: preguntas frecuentes

**¿Dónde está?**
En `https://staging.turnos.example`, en una cuenta de AWS separada de la de producción. Cada merge en main se despliega primero en staging y las pruebas de humo tienen que pasar antes de que empiece el canario de producción. Fuera del horario laboral está apagado; el horario y cómo encenderlo a deshoras están en `costes-aws.md` del repo `infraestructura`.

**¿Qué datos tiene?**
Una copia de producción anonimizada que se regenera el primer lunes de cada mes. La genera el comando `anonymize_dump` dentro de la cuenta de producción, y de allí solo sale el resultado ya anonimizado. Reglas principales:

- Nombres de pacientes y profesionales, sustituidos con Faker en castellano o portugués según la sede.
- Móviles y correos, sustituidos por valores falsos con el formato correcto. DNI, NIE y NIF, igual.
- Fechas de nacimiento desplazadas al azar hasta 90 días, para que las edades sigan siendo realistas.
- Notas administrativas, vaciadas.
- Los nombres de las clínicas se mantienen, para poder reproducir lo que escala soporte.

Las reglas están en `config/anonymization.yaml` y funcionan como lista blanca: cada columna tiene que aparecer como `keep`, `fake` o `null`. Si una migración añade una columna sin regla, el CI falla. Los cambios en ese archivo los aprueba Nuria Gil.

**¿Salen SMS o correos de verdad?**
No. Los SMS y los WhatsApp se escriben en el log, como en local, salvo los dirigidos a los móviles del equipo que figuran en `STAGING_SMS_ALLOWLIST`. Los correos solo llegan a direcciones `@teselia.example`. Stripe va en modo de prueba y Google usa un proyecto de OAuth de pruebas.

**Necesito una base para mí sola. ¿Cómo la pido?**
Por ejemplo, para ensayar una migración pesada o una importación grande sin estorbar a nadie. Abre un issue en este repo con la plantilla «Base de prueba». Plataforma restaura la última instantánea anonimizada en una instancia `staging-<tu-usuario>` y te deja la cadena de conexión en 1Password. Dura 5 días laborables y se puede prorrogar una vez. Hay como máximo 3 a la vez en todo el equipo, así que bórrala en cuanto termines.

**¿Y los entornos de previsualización?**
Si un pull request lleva la etiqueta `preview`, se crea `preview-pr-<número>` con los datos de `make seed`, no con la copia anonimizada. Se destruye al cerrar el pull request.

**¿Puedo copiar datos reales a staging para reproducir un fallo?**
No, nunca. Si un fallo solo se reproduce con los datos de una clínica concreta, se investiga en producción desde la consola interna, dejando registrado el motivo.
