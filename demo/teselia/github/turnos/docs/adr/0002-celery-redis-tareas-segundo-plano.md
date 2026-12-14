# ADR 0002: Celery y Redis para las tareas en segundo plano

- Fecha: 10 de febrero de 2020.
- Autora: Lucía Ferrer.
- Estado: aceptada.

## Contexto

Los recordatorios por correo salían de un cron que cada 15 minutos ejecutaba un comando de Django con un bucle sobre las citas. Con los SMS, previstos para la primavera, eso no iba a aguantar: cada llamada al proveedor tardaba entre 1 y 3 segundos, y un error a mitad del bucle dejaba sin aviso al resto de pacientes. Hacía falta una cola con reintentos y varios procesos trabajando en paralelo.

Opciones valoradas: Celery con RabbitMQ, Celery con Redis y django-rq.

## Decisión

Celery con Redis como broker.

- Redis ya lo usábamos como caché, así que no añadía otro servicio que operar. RabbitMQ da más garantías de entrega, pero era otro servidor que mantener para un equipo de tres personas.
- django-rq no tenía tareas periódicas integradas ni un enrutado por colas tan sencillo.

Configuración de partida, que sigue vigente:

- `task_ignore_result = True`. No guardamos resultados en Redis: el estado de un envío vive en PostgreSQL.
- `visibility_timeout` de una hora. Por eso no usamos `eta` ni `countdown` de más de una hora: Redis volvería a entregar la tarea antes de tiempo. Los recordatorios no se programan por adelantado; beat busca cada pocos minutos los que tocan.
- Una cola por tipo de trabajo, para que lo lento no frene lo urgente. Hoy son `recordatorios`, `informes` y `default`.

## Consecuencias

- Redis pasa a ser una pieza crítica: si se pierde, se pierden las tareas encoladas. Desde la migración a AWS en 2024 es ElastiCache con réplica.
- Celery entrega cada tarea al menos una vez, no exactamente una vez. Lo sabíamos desde el principio, pero los envíos no lo tuvieron en cuenta hasta INC-2026-09. Ver [ADR 0004](0004-idempotencia-envios-recordatorios.md).
- Las tareas tienen que ser cortas y no guardar estado entre ejecuciones; lo que tarda más de unos minutos se trocea en varias tareas.
