# Arquitectura de Turnos

Turnos es un monolito en Python con Django y una base de datos PostgreSQL 16. Las tareas en segundo plano, como el envío de recordatorios, van por una cola con Celery y Redis.

Todo corre en contenedores en AWS, en la región de Irlanda (eu-west-1), porque los datos de pacientes deben quedarse en la Unión Europea. La aplicación móvil para pacientes usa la misma API pública que la web.

Los recordatorios se envían por SMS y por correo. El proveedor de SMS se puede cambiar por configuración sin tocar el código.
