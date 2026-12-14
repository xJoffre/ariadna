+++
title = "Actualizar el proveedor de AWS de Terraform a la versión 6"
labels = ["infra"]
state = "open"
+++

Seguimos fijados en `hashicorp/aws` 5.x. He probado la 6 en una rama contra staging y el plan sale con 41 recursos con cambios. Casi todos son atributos que han cambiado de nombre o han dejado de existir; ninguno destruye ni recrea recursos, pero quiero revisarlos uno a uno.

Ventaja interesante: la 6 permite indicar la región en cada recurso, así que el módulo de alarmas de certificados de us-east-1 podría dejar de necesitar un proveedor con alias.

Plan:

1. PR solo con la actualización, sin ningún otro cambio, como pide el README.
2. Aplicar en staging y dejarlo una semana.
3. Revisar el plan de producción con alguien más del equipo antes de aplicar.

Bloqueado hasta que pase la ventana de cierre de año: no quiero tocar producción entre el 21 de diciembre y el 7 de enero.

— Hugo
