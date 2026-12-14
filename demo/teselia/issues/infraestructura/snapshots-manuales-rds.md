+++
title = "Borrar las instantáneas manuales antiguas de RDS"
labels = ["costes"]
state = "closed"
+++

La retención de 35 días solo se aplica a las copias automáticas. Las instantáneas manuales se quedan para siempre hasta que alguien las borra, y tenemos 64, la más antigua de 2023. Ocupan unos 4,3 TB y suponen alrededor de 380 €/mes en la factura.

La mayoría se hicieron antes de alguna migración «por si acaso» y nadie se acuerda de por qué.

Propuesta: conservar solo las que tengan un motivo claro y, a partir de ahora, que toda instantánea manual lleve la etiqueta `conservar-hasta` con una fecha. Un proceso semanal borraría las que hayan pasado esa fecha.

— Sergio

**Resuelto.** Hemos borrado 58 instantáneas y hemos conservado 6: la previa a la actualización de PostgreSQL 15 a 16 y cinco que Pablo ha pedido mantener hasta junio de 2027. La etiqueta `conservar-hasta` ya es obligatoria y la limpieza semanal corre desde el 30 de noviembre. El ahorro se verá completo en la factura de diciembre.
