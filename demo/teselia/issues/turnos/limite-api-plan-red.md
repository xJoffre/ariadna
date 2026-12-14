+++
title = "Subir el límite de peticiones de la API para las clínicas del plan Red"
labels = ["mejora", "api"]
state = "open"
+++

El límite de una clave de API es de 300 peticiones por minuto, igual para todos los planes. Red Fisio Levante sincroniza las agendas de sus 9 sedes con su propio programa de gestión cada 5 minutos y los lunes por la mañana recibe respuestas 429 durante unos 20 minutos. Lo ha pedido Raúl Domínguez en #producto.

**Propuesta:**

- Límite por plan, configurable en settings: Básico y Clínica siguen en 300; Red pasa a 1.200 peticiones por minuto.
- Añadir las cabeceras `X-RateLimit-Limit` y `X-RateLimit-Remaining` a todas las respuestas, para que los integradores puedan frenar antes de llegar al 429. Es un cambio compatible dentro de v2.
- Recomendar en la documentación de la API el parámetro `updated_since` en lugar de descargar la agenda entera cada vez, que es lo que hace hoy su integración.

**Antes de subirlo:** medir con Pablo Herrero cuánta carga añade a la base principal, que es la que atiende las lecturas de agenda.
