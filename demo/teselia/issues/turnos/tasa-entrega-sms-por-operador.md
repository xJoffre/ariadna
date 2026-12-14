+++
title = "Medir la tasa de entrega de SMS también por operador"
labels = ["mejora", "recordatorios"]
state = "open"
+++

La conmutación automática (ADR 0003) mide por país. Un fallo que afecta a un solo operador no llega al umbral del 85 % y no conmuta nunca.

Caso real: desde el 2 de diciembre, los SMS a móviles de Digi se quedan sin acuse (escalado de soporte de Psicología Marítim). La tasa de España sigue por encima del 85 %, así que no pasa nada, y no tenemos forma de mandar solo esos números por Altavoz SMS: los switches son por país.

**Propuesta:**

- Sacar el operador del código de red (MCC/MNC) que viene en el acuse de Mensajia. El prefijo del número no sirve, porque con la portabilidad no dice nada del operador.
- Calcular la tasa por país y operador, solo si hay al menos 100 envíos a ese operador en la última hora.
- Si un operador baja del umbral, mandar por Altavoz SMS solo los números de ese operador, usando el último operador conocido de cada número.

Responsable: Hugo Camps. Mientras tanto, el caso de Digi está abierto como incidencia con Mensajia.
