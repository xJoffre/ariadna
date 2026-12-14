+++
title = "La alarma de caducidad de certificados no cubre us-east-1"
labels = ["infra", "observabilidad"]
state = "closed"
+++

Revisando las acciones de INC-2026-11 he visto que la alarma de `DaysToExpiry` solo se creó en eu-west-1. Los certificados que usa CloudFront tienen que estar en us-east-1 y allí tenemos dos, `app.turnos.example` y `static.turnos.example`, sin ninguna alarma. Si se rompe su validación nos pasaría lo mismo que con la API.

Propuesta: que el módulo de alarmas de certificados reciba la región como parámetro y se instancie dos veces, con un proveedor de Terraform con alias para us-east-1. Ojo: las alarmas de us-east-1 publican en un tema SNS de esa región, así que hace falta una segunda integración con PagerDuty.

— Nuria

**Resuelto.** El módulo `alarmas-certificados` ya acepta la región y está desplegado en las dos. El 19 de noviembre lo probamos bajando temporalmente el umbral a 400 días y llegaron a PagerDuty las alertas de los dos certificados de CloudFront. Inventario final: 5 certificados en eu-west-1 y 2 en us-east-1, todos con alarma.
