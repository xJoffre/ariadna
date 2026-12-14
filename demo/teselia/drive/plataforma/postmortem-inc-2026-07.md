+++
title = "Postmortem INC-2026-07: SMS sin entregar en Portugal"
access = ["plataforma"]
+++

# Postmortem INC-2026-07: SMS sin entregar en Portugal

- Fecha: jueves 2 de julio de 2026
- Severidad: P2
- Duración: 5 horas, de 08:50 a 13:50 (hora de Valencia)
- Al mando: Marta Ruiz
- Redacta: Hugo Camps, 8 de julio de 2026

## Resumen

Mensajia, nuestro proveedor principal de SMS, aceptaba los envíos a números portugueses (+351) pero no los entregaba. Su API respondía bien, así que Turnos daba los mensajes por enviados. No pasamos a Altavoz SMS hasta cinco horas después porque la conmutación era manual y movía el tráfico de todos los países a la vez.

## Cronología

- 08:50: dejan de llegar los acuses de entrega de Portugal. No hay ninguna alerta sobre acuses.
- 10:35: Beatriz Ruano avisa en #incidentes de que pacientes de Clínica Atlântico no han recibido el recordatorio.
- 11:05: se declara P2. Mensajia confirma por teléfono un fallo en un agregador portugués, sin plazo de solución.
- 11:40 a 13:30: se discute si cambiar de proveedor. El interruptor era global: pasar a Altavoz SMS también movía España, que funcionaba bien, y nunca habíamos probado Altavoz con todo el volumen.
- 13:50: Marta decide conmutar todo a Altavoz SMS. Los acuses de Portugal se recuperan en minutos.
- 18:10: Mensajia restablece la ruta. Volvemos a la configuración normal a la mañana siguiente.

## Causa raíz

Dos fallos a la vez: la caída de la ruta portuguesa de Mensajia y una detección que dependía de las quejas de las clínicas. El respaldo existía, pero activarlo era una decisión manual con demasiado alcance y sin criterio escrito.

## Impacto

- 4.860 recordatorios por SMS a Portugal sin entregar.
- 27 clínicas portuguesas con citas ese día. Clínica Atlântico contó 11 ausencias por la tarde.
- Los recordatorios por correo no se vieron afectados.

## Qué salió bien

- Beatriz escaló con la primera queja, sin esperar a confirmar.
- Altavoz SMS absorbió todo el volumen sin errores.

## Qué salió mal

- Casi dos horas para detectarlo y otras dos de debate.
- Nadie sabía cuándo estaba justificado conmutar.

## Acciones

| Acción | Responsable | Fecha | Estado |
|---|---|---|---|
| Alerta de PagerDuty por tasa de entrega en cada país | Pablo Herrero | 24 de julio de 2026 | Hecha |
| Conmutación automática a Altavoz SMS por país: si la tasa de entrega de un país cae por debajo del 85 % durante 10 minutos, ese país pasa al respaldo | Hugo Camps | 20 de agosto de 2026 | Hecha |
| Enviar cada mes el 5 % del tráfico real por Altavoz SMS para tenerlo siempre probado | Sergio Navarro | 31 de agosto de 2026 | Hecha |
| Revisar las condiciones de servicio con Mensajia | Marta Ruiz | 30 de septiembre de 2026 | Hecha |
