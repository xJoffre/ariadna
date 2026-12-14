# Turnos

Turnos es la aplicación con la que las clínicas gestionan citas, recordatorios y cobros a sus pacientes. Este repositorio contiene el monolito Django, la API pública v2, la app de pacientes en React Native y la configuración de despliegue. La infraestructura de AWS (Terraform) y los runbooks de guardia están en el repo `infraestructura`; los escalados de soporte llegan por el repo `soporte`.

## Requisitos

- Docker con Docker Compose y GNU Make.
- uv y Python 3.12, solo si quieres ejecutar herramientas fuera de los contenedores.
- Node 20, solo para la app móvil.

## Arrancar en local

```
cp .env.example .env
make up        # web, worker, beat, postgres, pgbouncer, redis y mailpit
make migrate   # aplica las migraciones
make seed      # carga datos de prueba
```

La web queda en http://localhost:8000 y la consola interna en http://localhost:8000/staff/. Los correos no salen a internet: se leen en Mailpit, en http://localhost:8025. Los SMS y los WhatsApp tampoco: el worker los escribe en su log con el prefijo `[sms-sandbox]`.

`make seed` crea dos clínicas, «Clínica Demo Valencia» y «Clínica Demo Porto», con 5 profesionales y unas 300 citas repartidas en las próximas cuatro semanas. El usuario es `demo@turnos.local` y la contraseña se imprime al final del comando.

Otros comandos:

- `make test`: pruebas de Python.
- `make lint`: Ruff, mypy e import-linter.
- `make shell`: consola de Django dentro del contenedor.
- `make reset-db`: borra la base local y la crea de nuevo.

App móvil: `cd mobile && npm install && npm run ios` (o `npm run android`). Por defecto apunta a la API local.

## Estructura

```
apps/
  accounts/      usuarios, roles, verificación en dos pasos y SSO
  scheduling/    citas, huecos, profesionales y sedes
  patients/      fichas de pacientes e importadores
  reminders/     recordatorios por correo, SMS y WhatsApp
  payments/      cobros, devoluciones y suscripciones con Stripe
  integrations/  Google Calendar y exportación a Outlook
  reports/       informes de ocupación
  api/           API pública v2
  staff/         consola interna de soporte y Plataforma
webhooks/        servicio aparte para los acuses de WhatsApp
config/          settings por entorno (local, staging, production)
deploy/          definiciones de tarea de ECS y variables por entorno
mobile/          app de pacientes
docs/            documentación técnica y ADR
```

## Documentación

- Visión general: [arquitectura](docs/arquitectura-turnos.md), [base de datos](docs/base-de-datos.md), [observabilidad](docs/observabilidad.md).
- Cómo trabajamos: [revisión de código](docs/revision-codigo.md), [estilo](docs/estilo-codigo.md), [tests](docs/estrategia-tests.md), [despliegues](docs/despliegues.md), [staging](docs/entorno-staging.md), [dependencias](docs/gestion-dependencias.md), [feature flags](docs/feature-flags.md), [migraciones sin parada](docs/migraciones-sin-parada.md).
- Funcionalidades: [API v2](docs/api-publica-v2.md), [autenticación](docs/autenticacion.md), [recordatorios](docs/recordatorios.md), [pagos](docs/pagos-stripe.md), [app móvil](docs/app-movil.md), [Google Calendar y Outlook](docs/google-calendar.md), [importación de pacientes](docs/importacion-pacientes.md).
- Decisiones de arquitectura: [docs/adr](docs/adr/).

Dudas sobre la aplicación, en #producto; sobre infraestructura, en #plataforma.
