# Estilo de código

Lo que puede comprobar una máquina lo comprueba el CI, no quien revisa. Esta guía recoge lo que el CI comprueba y las pocas cosas que no.

## Python

- Formato y lint con Ruff (`make lint`), con líneas de 100 caracteres como máximo. El hook de pre-commit lo aplica antes de cada commit.
- Complejidad ciclomática máxima de 10 por función (regla C901). Si una función la pasa, se divide. Las excepciones llevan `# noqa: C901` y una línea que explique por qué.
- Tipos: mypy en modo estricto en `apps/payments` y `apps/reminders`; en el resto, al menos las funciones públicas tipadas.
- Una app solo usa otra a través de su módulo `services.py`. Lo comprueba import-linter ([ADR 0001](adr/0001-monolito-modular-django.md)).
- Nada de `print`. Se usa el logger del módulo y los datos van en `extra`, no metidos en el texto con f-strings, para que salgan como campos del JSON (ver [observabilidad](observabilidad.md)).
- Las consultas complejas no se escriben en las vistas: van en el `queries.py` de cada app.
- Las tareas de Celery se nombran con un verbo: `send_reminder`, `sync_calendar`.

## Idioma

- Código, identificadores, comentarios y mensajes de log en inglés.
- Textos para el usuario, siempre con `gettext`, en castellano, catalán, euskera y portugués.
- Excepción histórica: las colas de Celery (`recordatorios`, `informes`) y los flags de waffle tienen nombre en español. No se renombran, porque los usan los runbooks y las alarmas, y lo nuevo de esos dos tipos sigue la misma costumbre para no mezclar.

## TypeScript (app móvil)

- ESLint y Prettier con la configuración de `mobile/`.
- Componentes funcionales con hooks; nada de componentes de clase en código nuevo.
- Ningún texto visible escrito en un componente: todo va a `mobile/src/i18n/`.

## Base de datos

- Tablas y columnas en inglés y snake_case; las tablas en plural (`reminder_sends`, `stripe_events`).
- Una migración hace una sola cosa. Cómo encadenarlas sin parar el servicio: [migraciones sin parada](migraciones-sin-parada.md).

## Ramas y commits

- Ramas con el formato `tipo/descripcion-corta`: `fix/recordatorios-canarias`, `feat/pago-al-reservar`.
- Mensajes de commit en español, en imperativo y con el número del issue al final: «Corrige la hora de los recordatorios en Canarias (#4612)».
