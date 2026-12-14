+++
title = "Acta de la reunión semanal de Plataforma, 15 de octubre de 2026"
access = ["plataforma"]
+++

# Reunión semanal de Plataforma, 15 de octubre de 2026

Jueves, de 10:00 a 10:45, sala Albufera y videollamada. Asisten Marta Ruiz, Pablo Herrero, Sergio Navarro, Nuria Gil, Hugo Camps y tres personas más del equipo. Toma notas: Nuria Gil.

## Orden del día

1. Prueba de restauración del cuarto trimestre
2. Infraestructura para WhatsApp
3. Fargate con procesadores Graviton
4. Varios

## Notas

**1. Prueba de restauración.** Pablo propone hacerla el martes 3 de noviembre con la copia de la noche anterior. La del tercer trimestre tardó 2 h 40 min de principio a fin; la meta es bajar de 2 horas usando una instancia más grande solo durante la prueba.

**2. WhatsApp.** Meta Cloud API manda los acuses de entrega por webhook. Elena Roca pidió por Slack tenerlo listo para pruebas internas el 1 de diciembre. Hugo propone recibir los webhooks en un servicio aparte, fuera de /api/v2, para que un pico de acuses no afecte a la API pública. Todos de acuerdo.

**3. Graviton.** Sergio ha medido en staging que las tareas web en ARM salen un 18 % más baratas con el mismo rendimiento. Falta confirmar que todas las dependencias tienen versión para ARM.

**4. Varios.** Nuria recuerda que la revisión de seguridad anual empieza el 2 de noviembre y que necesitará a una persona por área durante dos días.

## Decisiones

- La prueba de restauración del T4 será el 3 de noviembre.
- Los webhooks de WhatsApp tendrán su propio servicio en ECS, con autoescalado independiente.
- Graviton solo pasa a producción si staging aguanta dos semanas sin incidencias.

## Tareas

| Tarea | Responsable | Fecha |
|---|---|---|
| Lista de dependencias sin versión para ARM | Sergio Navarro | 22 de octubre |
| Calendario de la revisión de seguridad | Nuria Gil | 20 de octubre |
| Diseño del servicio de webhooks de WhatsApp | Hugo Camps | 29 de octubre |
| Entorno aislado para la prueba de restauración | Pablo Herrero | 30 de octubre |
