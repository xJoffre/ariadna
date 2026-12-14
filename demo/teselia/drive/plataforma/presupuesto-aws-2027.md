+++
title = "Presupuesto de AWS 2027"
access = ["plataforma"]
+++

# Presupuesto de AWS 2027

Responsable: Sergio Navarro. Aprobado por Lucía Ferrer el 30 de noviembre de 2026.

El presupuesto para 2027 es de **18.400 € al mes** (220.800 € al año), frente a una media de 16.200 €/mes en 2026. La subida viene del crecimiento de clínicas, del lanzamiento de WhatsApp en el primer trimestre y del pago al reservar en el segundo. Sin las medidas de ahorro de abajo, la previsión salía en 20.100 €/mes.

## Desglose mensual por servicio

| Servicio | €/mes | Notas |
|---|---:|---|
| ECS Fargate (web y workers de Celery) | 6.100 | Con Compute Savings Plan |
| RDS PostgreSQL 16 (principal Multi-AZ y réplica) | 4.900 | Instancias reservadas |
| NAT Gateway y transferencia de datos | 1.300 | |
| Copias de seguridad y S3 | 1.250 | Retención de 35 días |
| CloudWatch y registros | 1.150 | |
| ElastiCache Redis | 900 | |
| Plan de soporte Business | 900 | |
| Balanceadores, CloudFront y WAF | 850 | |
| Amazon SES | 450 | Correos de recordatorio |
| Reserva para imprevistos | 600 | Solo con aprobación de Marta Ruiz |
| **Total** | **18.400** | |

Los SMS y WhatsApp no están aquí: se pagan a Mensajia, Altavoz SMS y Meta, fuera de la factura de AWS.

## Medidas de ahorro incluidas

1. **Compute Savings Plan a un año** para Fargate, sin pago por adelantado: 700 €/mes.
2. **Instancias reservadas de RDS** a un año para la principal y la réplica: 400 €/mes.
3. **Retención de CloudWatch de 90 a 30 días**; lo anterior se archiva en S3: 250 €/mes.
4. **Endpoints de VPC para S3 y ECR**, para que ese tráfico no pase por el NAT Gateway: 200 €/mes.
5. **Staging apagado** de 21:00 a 7:00 y los fines de semana: 150 €/mes.

En total, 1.700 €/mes. Las dos primeras obligan a un compromiso de un año; Lucía Ferrer lo autorizó junto con el presupuesto.

## Seguimiento

- AWS Budgets avisa en #plataforma cuando el gasto previsto del mes supera el 85 % del presupuesto, y otra vez al llegar al 100 %.
- Sergio revisa el gasto real la primera semana de cada mes y lo presenta en la reunión semanal de Plataforma.
- Si dos meses seguidos se supera el presupuesto, Marta Ruiz y Sergio lo revisan con Lucía Ferrer y se decide qué recortar o si se amplía.
- Cualquier servicio nuevo de AWS que cueste más de 300 €/mes necesita el visto bueno de Sergio antes de crearse.
