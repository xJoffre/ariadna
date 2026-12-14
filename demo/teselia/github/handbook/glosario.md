# Glosario interno

Palabras y siglas que oirás en Teselia desde el primer día. Si echas en falta alguna, añádela con un pull request.

**ARR**: ingresos recurrentes anuales. La cifra con la que medimos el tamaño del negocio: lo que facturaríamos en un año con las suscripciones activas hoy.

**Ausencia**: cita a la que el paciente no se presenta sin avisar. Es el problema que Turnos existe para resolver; en inglés lo verás como *no-show*.

**Buddy**: compañero de otro equipo que acompaña a cada persona nueva durante su primer mes.

**Canario**: versión nueva de Turnos que recibe una parte pequeña del tráfico antes de llegar a todos. Ver la documentación de despliegues.

**Cita fantasma**: cita que existe en la base de datos sin ningún paciente vinculado. Casi siempre sale de una importación desde CSV o desde otro programa que falló a medias. Soporte las detecta porque la clínica ve huecos ocupados que no puede abrir.

**Cliente dormido**: clínica que sigue pagando pero no ha creado ninguna cita en los últimos 30 días. Es la señal de alarma más fiable de que se va a dar de baja, y Clínicas la revisa cada lunes.

**Flag**: interruptor que activa o desactiva una función de Turnos sin desplegar. Usamos la librería django-waffle.

**Hueco recuperado**: cita cancelada que la clínica vuelve a ocupar con otro paciente antes de la hora. Es la métrica favorita de las clínicas y la que más enseñamos en las demos.

**Martes de oficina**: el día de la semana en que todo el mundo viene a la oficina.

**N1, N2, N3**: niveles de soporte. N1 resuelve dudas de uso, N2 configura integraciones y diagnostica, N3 es Producto o Plataforma a través de un issue.

**NPS**: índice de recomendación neto. Preguntamos a las clínicas, del 0 al 10, si recomendarían Turnos.

**P1, P2, P3**: gravedad de un incidente, de mayor a menor. Ver el runbook de incidentes.

**La réplica**: la copia de solo lectura de la base de datos de producción. Todo informe o análisis va contra ella.

**Respaldo**: el proveedor de SMS secundario, que entra solo si el principal falla.

**Sede**: cada local físico de una clínica. Solo el plan Red permite varias sedes en una misma cuenta.

**Teselero, teselera**: persona que trabaja en Teselia. Informal, pero lo verás en los anuncios de #general.
