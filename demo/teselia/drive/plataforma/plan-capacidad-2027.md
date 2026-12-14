+++
title = "Plan de capacidad 2027"
access = ["plataforma"]
+++

# Plan de capacidad 2027

Autor: Pablo Herrero. Revisado con Sergio Navarro para que cuadre con el presupuesto de AWS 2027. Próxima revisión: julio de 2027.

## Supuestos

- Pasamos de 340 clínicas a unas 450 a final de 2027, en línea con el objetivo de 2 M € de ARR.
- WhatsApp, desde el primer trimestre, no añade recordatorios: sustituye una parte de los SMS. Suponemos que en diciembre de 2027 el 30 % de lo que hoy va por SMS irá por WhatsApp.
- El pago al reservar, en el segundo trimestre, añade escrituras en base de datos (cobros y devoluciones), pero no recordatorios.

## Recordatorios

| | Media 2026 | Junio 2027 | Diciembre 2027 |
|---|---|---|---|
| Recordatorios al mes | 1,8 M | 2,2 M | 2,6 M |
| Pico de envío por minuto | 3.100 | 3.800 | 4.500 |

El pico llega a las 9:00, cuando salen los recordatorios de las primeras citas del día siguiente. Hoy los workers de Celery escalan de 4 a 12 tareas y aguantan el pico con margen. Decisión: subir el máximo a 20 tareas en marzo, antes de lanzar WhatsApp, porque los webhooks de acuses de Meta también pasan por la cola.

Redis no es un problema: usa 2,1 GB de los 6,4 GB del nodo.

## Base de datos

| | Hoy | Diciembre 2027 (previsto) |
|---|---|---|
| Tamaño de la principal | 420 GB | 610 GB |
| Crecimiento al mes | 13 GB | 16 GB |
| Filas de `appointment_events` | 180 M | 290 M |

El volumen de la principal es de 1 TB, así que el espacio alcanza para todo 2027. El problema es `appointment_events`: las consultas de historial ya tardan más de un segundo en las clínicas grandes.

Decisiones:

1. Particionar `appointment_events` por mes antes del lanzamiento del pago al reservar, sin parada de servicio.
2. Archivar en S3 los eventos de más de 24 meses, que solo se consultan para auditoría.
3. Una segunda réplica para los informes de ocupación de varias sedes, previstos en la hoja de ruta para el cuarto trimestre, se evaluará en julio. No está en el presupuesto de 2027.

## Disparadores

Se revisan el primer jueves de cada mes en la reunión de Plataforma:

- CPU media de la principal por encima del 60 % dos semanas seguidas: se sube de clase la instancia.
- Disco de la principal por encima del 75 %: se amplía el volumen.
- Retraso de la cola de recordatorios de más de 5 minutos en el pico: se sube el máximo de workers.
- Memoria de Redis por encima del 70 %: se cambia a un nodo mayor.
