+++
title = "Retro de Plataforma 2026"
access = ["plataforma"]
+++

# Retro de Plataforma 2026

Viernes 4 de diciembre de 2026, de 10:00 a 12:00, en la oficina. Facilitó Tomás Vidal, de Producto, para que nadie del equipo tuviera que moderar y opinar a la vez. Estuvimos los nueve. Formato: mantener, cambiar y probar, con 3 votos por persona en cada columna.

## El año en cuatro números

- 486 despliegues a producción; el canario echó atrás 9 sin que ningún cliente lo notara.
- 5 incidentes con postmortem: dos P1, dos P2 y un P3.
- 1.312 alertas en PagerDuty, y en el 58 % no había nada que hacer.
- Disponibilidad del 99,93 %, por encima del objetivo del 99,9 %.

## Mantener

1. **Postmortems sin culpables y con fecha en cada acción** (11 votos). Todas las acciones de 2026 están cerradas o en plazo.
2. **Canario con vuelta atrás automática** (8 votos). Nos ha ahorrado al menos dos incidentes.
3. **Miércoles por la tarde sin reuniones** (6 votos). Nadie quiere tocarlo.

## Cambiar

1. **Ruido de alertas** (10 votos). Si más de la mitad de las alertas no piden nada, la guardia acaba ignorándolas. Responsable: Pablo Herrero.
2. **Los cambios de configuración se revisan peor que el código** (8 votos). Los dos P1 del año salieron de una variable de ECS y de una migración de DNS. Responsable: Hugo Camps.
3. **Nos enteramos por los clientes** (6 votos). En el INC-2026-07, el INC-2026-09 y el INC-2026-12 el primer aviso fue una queja, no una alerta. Responsable: pendiente.
4. **Conocimiento en pocas cabezas** (3 votos). En julio solo dos personas sabían cambiar de proveedor de SMS. Responsable: pendiente.

## Probar en 2027

- **Un día de juego por trimestre**: provocar un fallo en staging y resolverlo como si fuera real. El primero, una caída de Redis en febrero.
- **Guardias en dos grupos de cuatro**, uno por trimestre, para que cada persona tenga meses enteros sin guardia. Ya se aplica en el calendario del primer trimestre.
- **Postmortem en voz alta**: leer cada postmortem en la reunión general del lunes, en 5 minutos, para que lo conozca toda la empresa.

## Lo que se dijo y no cabe en una columna

Varias personas comentaron que el segundo semestre fue más tranquilo que el primero, pero que eso se debe más a la suerte que a los cambios. Marta pidió que la retro de 2027 empiece revisando esta lista.
