+++
title = "El borrado RGPD no limpia el nombre del paciente en el detalle del informe de ocupación"
labels = ["bug", "informes"]
state = "open"
+++

Viene del escalado de soporte de Espai Psicologia Russafa (solicitud RGPD-2026-047). Fecha límite legal: 20 de diciembre.

**Causa encontrada:** el detalle por cita del informe de ocupación no lee el nombre de `patients`, sino de `appointments.patient_label`, una copia del nombre que se guarda en cada cita para pintar la agenda semanal sin hacer join. La agenda ya comprueba si el paciente está anonimizado antes de mostrar esa columna; el informe no. Y `erase_patient` borra la ficha, pero no vacía `patient_label`.

Una consulta en la réplica encuentra 63 pacientes borrados por RGPD desde 2024 cuyo nombre sigue en alguna cita.

**Arreglo:**

1. `erase_patient` sustituye `patient_label` por «Paciente anonimizado» en todas sus citas.
2. Migración de datos para los 63 pacientes ya borrados.
3. Prueba que borra un paciente y recorre la agenda, el informe y la exportación CSV.
4. Pasar a soporte la lista de solicitudes afectadas para el registro.

Responsable: Pablo Herrero.
