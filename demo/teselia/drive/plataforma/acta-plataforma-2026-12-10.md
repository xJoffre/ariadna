+++
title = "Acta de la reunión semanal de Plataforma, 10 de diciembre de 2026"
access = ["plataforma"]
+++

# Reunión semanal de Plataforma, 10 de diciembre de 2026

Jueves 10 de diciembre, 10:00. Estamos todo el equipo menos Nuria Gil, que se incorpora a mitad. Notas: Sergio Navarro.

**INC-2026-12.** Pablo Herrero presenta el postmortem de los informes lentos. Se aceptan las cuatro acciones tal cual. Marta Ruiz insiste en que el test de consultas a la réplica entre antes de las vacaciones.

**WhatsApp.** Las pruebas internas empezaron el 1 de diciembre, como estaba previsto. El servicio de webhooks recibió 3.400 acuses en la primera semana sin un solo error. Hugo Camps quiere repetir la prueba con 10 veces más carga antes del lanzamiento.

**Guardias.** Se aprueba el calendario del primer trimestre de 2027 con los cambios que ya se habían hablado; Hugo lo publica mañana. Para Navidad: Sergio cubre del 21 al 28 de diciembre y Nuria del 28 de diciembre al 4 de enero.

**Despliegues en Navidad.** Del 21 de diciembre al 7 de enero solo se despliegan correcciones de incidentes P1 o P2, y siempre con el visto bueno de Marta. Lo demás espera al 8 de enero.

**Revisión de seguridad.** Nuria cuenta que el informe final ya está en Drive. Pide ayuda con el rol de despliegue de CI, que sigue con demasiados permisos; Hugo se ofrece.

**Retro 2026.** Marta recuerda que las acciones de la retro del 4 de diciembre necesitan responsable con nombre antes del viernes 18.

**Varios.** Sergio confirma que termina mañana de pasar los certificados y la zona DNS a Terraform.

## Decisiones

1. Congelación de despliegues del 21 de diciembre al 7 de enero, con la excepción de P1 y P2.
2. Prueba de carga de webhooks de WhatsApp a 10 veces el volumen actual antes del lanzamiento.
3. Calendario de guardias del T1 aprobado.

## Tareas

| Qué | Quién | Para cuándo |
|---|---|---|
| Publicar el calendario de guardias del T1 en #plataforma | Hugo Camps | 11 de diciembre |
| Anunciar la congelación en #despliegues y #producto | Marta Ruiz | 14 de diciembre |
| Prueba de carga de webhooks | Hugo Camps | 17 de diciembre |
| Rol de CI con permisos mínimos, junto con Nuria | Hugo Camps | 15 de enero de 2027 |
| Responsables de las acciones de la retro | Marta Ruiz | 18 de diciembre |
