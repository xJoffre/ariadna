# Mantenimiento programado y aviso a clientes

Responsable: Marta Ruiz.

Algunos cambios cortan Turnos durante un rato: una actualización mayor de PostgreSQL, un cambio en la red o la sustitución de Redis. Esos cambios se hacen en una ventana de mantenimiento anunciada a las clínicas con antelación.

## La ventana

- Domingo de 6:00 a 8:00, hora peninsular española (de 5:00 a 7:00 en Portugal).
- Como máximo una ventana al mes.
- Durante la ventana no se puede entrar en la web ni en la app, y los pacientes no pueden reservar online. Los recordatorios que tocaba enviar en ese intervalo salen al terminar.

## Calendario de avisos

| Cuándo | Qué | Quién |
|---|---|---|
| 10 días antes | Issue en este repo con el plan, la vuelta atrás y la duración prevista | Quien hace el mantenimiento |
| 7 días antes | Correo a todas las clínicas y aviso en estado.turnos.example | Sofía Lara (Clínicas), con la plantilla de abajo |
| 7 días antes | Llamada o correo personal a las cuentas del plan Red | Raúl Domínguez |
| 48 horas antes | Banner dentro de Turnos | Producto |
| Al terminar | Actualizar estado.turnos.example y escribir en #clinicas | Quien hace el mantenimiento |

Si la ventana se alarga más de 30 minutos sobre lo previsto, se trata como un incidente P2 y se sigue `incidentes.md`.

## Plantilla del correo

Beatriz Ruano prepara la versión en portugués con la hora de Lisboa.

> **Asunto:** Mantenimiento programado de Turnos el domingo [fecha]
>
> Hola, [nombre de la clínica]:
>
> El domingo [fecha], de 6:00 a 8:00 (hora peninsular), haremos un mantenimiento en Turnos para [motivo en una frase sencilla].
>
> Durante esas dos horas no podréis acceder a la web ni a la app, y vuestros pacientes no podrán reservar citas online. Los recordatorios previstos para ese intervalo se enviarán en cuanto terminemos.
>
> No tenéis que hacer nada. Si os surge cualquier duda, escribidnos por el canal de soporte habitual.
>
> Un saludo,
> El equipo de Teselia

## Lo que no se hace

No se programa un mantenimiento el domingo anterior a un festivo nacional ni durante la semana de Fallas: muchas clínicas de Valencia cambian sus horarios y el lunes siguiente es más intenso de lo normal.
