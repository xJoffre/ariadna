+++
title = "Endpoints de VPC para ECR y S3 para reducir el gasto en NAT"
labels = ["costes", "infra"]
state = "open"
+++

En noviembre el NAT Gateway de producción nos costó 1.130 €, alrededor del 7 % de la factura del mes. Casi todo es tráfico de las tareas de Fargate descargando la imagen de Turnos desde ECR en cada despliegue y en cada escalado. La imagen pesa 1,4 GB y cada día arrancan decenas de tareas.

Propuesta:

- Endpoint de tipo gateway para S3 (gratuito; las capas de las imágenes de ECR se sirven desde S3).
- Endpoints de interfaz para `ecr.api` y `ecr.dkr` en las tres zonas de disponibilidad.
- Aparte, revisar con Producto si podemos bajar el tamaño de la imagen con una construcción en varias etapas.

Estimación: ahorro de unos 650 €/mes. Los endpoints de interfaz cuestan unos 45 €/mes en total.

Pendiente: Nuria tiene que revisar las políticas de los endpoints antes de aplicarlo, porque es un cambio de red. Lo probamos primero en staging.

— Sergio
