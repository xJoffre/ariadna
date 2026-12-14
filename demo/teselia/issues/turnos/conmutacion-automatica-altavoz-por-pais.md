+++
title = "Conmutar a Altavoz SMS de forma automática y por país"
labels = ["mejora", "recordatorios"]
state = "closed"
+++

Acción de INC-2026-07. Durante 5 horas Mensajia no entregó los SMS a Portugal y tardamos en pasar a Altavoz SMS porque el cambio era manual y movía España y Portugal a la vez.

Propuesta:

- Medir la tasa de entrega de Mensajia por país, contando como fallo tanto los rechazos como los mensajes sin acuse.
- Si un país baja del 85 % durante 10 minutos, pasarlo solo a él a Altavoz SMS y avisar a la guardia.
- Dejar la vuelta a Mensajia como paso manual.
- Mantener los switches de waffle para forzar el respaldo a mano por país.

Decisión y alternativas descartadas en el ADR 0003.

— Hugo

**Hecho.** En producción desde el 20 de agosto. Antes se probó en staging con el simulador de Mensajia devolviendo errores solo a números +351: Portugal conmutó a los 10 minutos y España siguió por Mensajia. Cerrado.
