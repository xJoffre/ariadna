+++
title = "Usar el país de la sede al normalizar móviles sin prefijo"
labels = ["mejora", "importacion"]
state = "open"
+++

Al normalizar teléfonos con `phonenumbers` usamos siempre España como región por defecto. Para una clínica portuguesa, un móvil escrito sin prefijo, como `912 345 678`, se interpreta como un fijo de Madrid (`+34 912 345 678`). El recordatorio falla porque el proveedor dice que no es un móvil, y la clínica no entiende por qué.

Pasa en la importación por CSV, en el formulario de recepción y en la API. En la última alta portuguesa, una clínica de Braga, 1.870 de los 2.300 móviles importados venían sin prefijo y hubo que corregirlos a mano antes de confirmar.

**Propuesta:**

- Usar como región por defecto el país de la sede del paciente.
- En la importación, mostrar en el resumen cuántos números se han completado con el prefijo de la sede.
- Un comando para revisar los pacientes de sedes portuguesas que hoy tienen un número `+34` fijo y avisar a cada clínica con la lista.

Lo han pedido Beatriz Ruano y Sofía Lara.
