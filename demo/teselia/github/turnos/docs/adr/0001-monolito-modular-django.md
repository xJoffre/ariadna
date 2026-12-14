# ADR 0001: Monolito modular con Django

- Fecha: 18 de marzo de 2019. Revisada el 10 de junio de 2024.
- Autora: Lucía Ferrer. Revisión de 2024: Marta Ruiz.
- Estado: aceptada.

## Contexto

Teselia tenía dos semanas de vida, dos fundadores y un programador a media jornada, y había que tener una agenda usable por la primera clínica antes del verano. Se valoraron tres opciones: servicios separados desde el principio (agenda, pacientes, avisos), un monolito en Django y un monolito en Node con Express.

## Decisión

Un único proyecto Django con una sola base de datos PostgreSQL, dividido en apps por dominio: `scheduling`, `patients`, `reminders`, etc. Una app no toca los modelos de otra; usa las funciones públicas de su `services.py`.

Descartamos los servicios separados porque, con una persona programando, cada servicio más era un despliegue, una base de datos y unos logs más que vigilar, y las fronteras entre dominios todavía no estaban claras. Descartamos Node porque Lucía llevaba años con Python y porque el admin de Django nos daba la consola interna casi gratis.

## Revisión de 2024

Con Producto ya repartido en varios equipos, la regla del `services.py` se incumplía en muchos sitios: Marta Ruiz contó 212 importaciones cruzadas de modelos. Se añadió import-linter con dos contratos, comprobados en `make lint`:

1. Ninguna app importa los `models` de otra.
2. Las apps de dominio no importan `api` ni `staff`; la dependencia va siempre de fuera hacia dentro.

Las 212 importaciones se corrigieron en seis semanas, con una lista de excepciones que se fue vaciando y que hoy está vacía.

## Consecuencias

- Un solo despliegue y una sola base: una transacción puede cubrir a la vez la cita, el cobro y el recordatorio.
- Escalamos por tipo de proceso (web, worker, beat), no por dominio.
- Un despliegue malo afecta a todo. De ahí el canario de [despliegues](../despliegues.md).
- Sacar algo del monolito exige dos condiciones: que escale de forma muy distinta al resto y que no necesite leer tablas del monolito. Hasta hoy solo lo ha cumplido `webhooks/`, el receptor de acuses de WhatsApp, en 2026.
