+++
title = "Recordatorios por WhatsApp para todas las clínicas"
labels = ["mejora", "recordatorios"]
state = "open"
+++

Hoja de ruta 2027, primer trimestre. Objetivo: WhatsApp disponible en todos los planes antes del 31 de marzo. Responsable: Elena Roca. Diseño en `docs/recordatorios-whatsapp.md` y decisión del proveedor en el ADR 0005.

Este issue sigue lo que falta hasta abrirlo a todas las clínicas:

- [x] Servicio `webhooks/` con verificación de firma, en su propio servicio de ECS
- [x] Pruebas internas desde el 1 de diciembre
- [x] Plantilla `recordatorio_cita_v1` aprobada en `es_ES`
- [ ] Plantilla aprobada en `pt_PT`
- [ ] Respaldo por SMS si no llega `delivered` en 15 minutos
- [ ] Recogida del consentimiento en recepción y en la página del enlace del SMS
- [ ] Prueba de carga del servicio de webhooks con 10 veces el volumen actual
- [ ] Máximo de workers de Celery subido a 20 tareas
- [ ] Piloto con clínicas reales (ver `docs/feature-flags.md`)
- [ ] Artículo y macros para soporte, en castellano y en portugués

Cuando todo esté marcado, el flag `recordatorios_whatsapp` pasa a todas las clínicas y empieza la cuenta de 90 días para retirarlo.
