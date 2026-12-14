# Control de costes de AWS

Responsable: Sergio Navarro.

El gasto de AWS es la segunda partida de costes de Teselia después de los sueldos, así que lo miramos cada semana y no solo cuando llega la factura.

## Rutina

- **Cada lunes**, Sergio publica en #plataforma el gasto de la semana anterior por servicio, comparado con la media de las cuatro semanas previas. Cualquier subida de más del 10 % en un servicio lleva una explicación o un issue con la etiqueta `costes`.
- **El primer día laborable de cada mes**, Sergio envía a Marta Ruiz y a Lucía Ferrer el cierre del mes frente al presupuesto anual.

## Alertas automáticas

- AWS Budgets avisa cuando la previsión del mes llega al 80 % del presupuesto mensual y cuando el gasto real llega al 100 %. Los avisos van a #plataforma y al correo de Sergio.
- Cost Anomaly Detection avisa cuando un servicio gasta 150 € más al día de lo esperado. La mayoría de las veces es un bucle de reintentos o un entorno que alguien olvidó apagar.

## Reglas

1. **Etiquetas obligatorias** en todo recurso: `equipo`, `servicio` y `entorno`. El CI rechaza los PR que crean recursos sin ellas. Lo que aparece sin etiquetas en el informe semanal se anuncia en #plataforma y, si nadie lo reclama en dos semanas, se para.
2. **Staging se apaga fuera de horario**: de lunes a viernes de 20:00 a 8:00 y todo el fin de semana, las tareas de ECS de staging bajan a cero y su RDS se detiene. Si necesitas staging a deshoras, escribe en #plataforma y Sergio o la guardia lo encienden.
3. **Cualquier recurso nuevo que cueste más de 500 €/mes** se anuncia en el PR con una estimación hecha con la calculadora de precios de AWS.
4. **Compromisos**: tenemos un Savings Plan de cómputo a un año que cubre la base de Fargate y reservas de instancia para la principal y la réplica de RDS. El Savings Plan vence el 1 de marzo de 2027; Sergio revisará en enero cuánto compromiso renovar.

## Qué no ahorramos

No se recortan las copias de seguridad, la réplica ni el Multi-AZ de la base principal para bajar la factura. Tampoco se apagan alarmas para ahorrar en CloudWatch. Si el presupuesto no da, se habla con Marta Ruiz antes de tocar nada que afecte a la disponibilidad.
