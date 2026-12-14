# ADR 0003: Conmutación automática de SMS por país

- Fecha: 16 de julio de 2026.
- Autor: Hugo Camps.
- Estado: aceptada. En producción desde el 20 de agosto de 2026.

## Contexto

En INC-2026-07, Mensajia aceptó durante 5 horas los SMS a Portugal sin entregarlos. Altavoz SMS estaba contratado como respaldo, pero el cambio era manual, movía todos los países a la vez y nadie tenía claro cuándo estaba justificado hacerlo.

## Opciones

1. **Seguir con el cambio manual, pero con un criterio escrito.** Descartada: sigue dependiendo de que alguien se dé cuenta a tiempo.
2. **Enviar cada SMS por los dos proveedores.** Descartada: duplica el coste y, cuando funcionan los dos, el paciente recibe dos mensajes.
3. **Conmutación automática global.** Descartada: castiga a un país que funciona por el fallo de otro.
4. **Conmutación automática por país.** Elegida.

## Decisión

Cada minuto, la tarea `evaluate_sms_routes` calcula la tasa de entrega de Mensajia en España y en Portugal sobre los últimos 10 minutos. Un envío cuenta como fallido si el proveedor lo rechaza o si a los 5 minutos no ha llegado su acuse de entrega. Si la tasa de un país se queda por debajo del 85 % durante 10 minutos seguidos, ese país pasa a Altavoz SMS y se avisa a la guardia.

Para no conmutar por ruido, la regla solo se evalúa si hay al menos 50 envíos del país en la ventana. Entre las 22:00 y las 8:00 no salen SMS, así que tampoco se evalúa.

La vuelta a Mensajia es manual, desde la consola interna, cuando Mensajia confirma que lo ha resuelto. Una vuelta automática haría que un proveedor que se recupera a ratos provocara conmutaciones de ida y vuelta.

Los switches `sms_forzar_altavoz_es` y `sms_forzar_altavoz_pt` permiten forzar el respaldo a mano sin esperar a la regla.

## Consecuencias

- Altavoz SMS tiene que estar preparado para asumir en cualquier momento todo el volumen de un país.
- Medir por país esconde los fallos que afectan a un solo operador: no llegan al umbral. Queda pendiente medir también por operador.
- La regla depende de que lleguen los acuses de entrega. Si Mensajia cambia el formato de sus acuses, la tasa caería a cero y conmutaríamos sin motivo; el job semanal contra los entornos de prueba de los proveedores lo detectaría antes.
