+++
title = "Acta de la reunión semanal de Plataforma, 12 de noviembre de 2026"
access = ["plataforma"]
+++

# Reunión semanal de Plataforma, 12 de noviembre de 2026

Modera Marta Ruiz. Asisten Pablo Herrero, Sergio Navarro, Nuria Gil, Hugo Camps y dos personas más del equipo. Notas: Hugo Camps.

### 1. Seguimiento del INC-2026-11

Repasamos las acciones del postmortem. Marta ya redirigió el alias de AWS y Nuria tendrá mañana la alerta de caducidad. Hugo hizo inventario de ACM: hay 14 certificados, y 3 de ellos ya no los usa nada. Sergio pide hasta el 11 de diciembre para pasar los certificados a Terraform, porque quiere llevar la zona DNS entera a la vez.

### 2. Prueba de restauración del T4

Se hizo el 3 de noviembre: restauración completa en 1 h 52 min, por fin por debajo de las 2 horas. Las comprobaciones de datos salieron bien. El runbook todavía hablaba de PostgreSQL 15 en dos pasos.

### 3. Graviton

Se aplaza. El importador de Gesden depende de un binario que solo existe para x86, y sin él no podemos mover las tareas web. Se retoma en el segundo trimestre de 2027.

### 4. Presupuesto de AWS 2027

Sergio enseña el borrador. Lucía Ferrer lo quiere aprobado antes de fin de mes. Marta pide que la reserva para imprevistos solo se pueda gastar con su visto bueno. Aceptado.

### 5. Revisión de seguridad

En curso desde el 2 de noviembre. La prueba de intrusión externa será del 16 al 18; Nuria pide que esos tres días no haya cambios de infraestructura.

### Decisiones

- Se borran los 3 certificados sin uso.
- Graviton queda para el T2 de 2027.
- Congelación de cambios de infraestructura del 16 al 18 de noviembre.

### Tareas

- [ ] Borrar los certificados sin uso: Hugo Camps, 19 de noviembre.
- [ ] Corregir el runbook de restauración: Pablo Herrero, 17 de noviembre.
- [ ] Versión final del presupuesto para Lucía: Sergio Navarro, 26 de noviembre.
- [ ] Avisar en #despliegues de la congelación: Nuria Gil, 13 de noviembre.
