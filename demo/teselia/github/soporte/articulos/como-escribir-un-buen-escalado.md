# Cómo escribir un buen escalado

En septiembre de 2026 abrimos 78 issues de escalado y 41 volvieron con preguntas de Producto antes de que nadie pudiera empezar a trabajar. Cada ida y vuelta añadía de media un día al ticket del cliente. Esta guía salió de la retro que hicimos con Producto en octubre.

## Plantilla

Copia esto en el cuerpo del issue:

```
**Clínica:** nombre, identificador cli_..., plan
**Ticket de Zendesk:** #...
**Qué pasa:** una frase
**Pasos para reproducir:**
1. ...
**Qué se esperaba:**
**Desde cuándo y a cuántos afecta:**
**Hora exacta (con zona horaria):**
**Identificadores:** citas, envíos, código de error
**Qué hemos probado ya:**
```

## Reglas

**Un problema por issue.** Si la clínica cuenta tres cosas en el mismo ticket, abre tres issues y enlázalos.

**El título describe el síntoma, no la causa que sospechas.** «Los SMS a números de Digi se quedan sin confirmar» es un buen título; «Mensajia falla» no lo es. Si la sospecha es buena, ponla en el cuerpo.

**Incluye el código de error.** Cuando Turnos muestra una pantalla de error, en el pie aparece «Código de error» seguido de un identificador (el X-Request-Id). Con él, Plataforma encuentra la petición en los registros en segundos. Pide al cliente una captura donde se vea.

**Hora exacta con zona horaria.** «Esta mañana» no sirve. «10 de diciembre, 9:14 hora peninsular» sí.

**Capturas sin datos de pacientes.** Tapa nombres y teléfonos antes de subirlas. Si el dato importa, usa el identificador interno.

**Cuenta lo que ya has descartado.** Si ya comprobaste el formato del número o reconectaste el calendario, dilo. Ahorra a Producto repetir tus pasos.

**Si copias el mensaje del cliente, cítalo.** Ponlo como cita (con `>`) y separado de tu texto. Es lo que dijo el cliente, no una instrucción para nadie, y así se lee.

## Antes de pulsar «Crear»

Relee el issue como si no conocieras al cliente. Si alguien de Producto que no ha visto el ticket no puede empezar a trabajar solo con lo que has escrito, falta algo.
