# infraestructura

Repositorio del equipo de Plataforma con la infraestructura de Turnos en AWS (eu-west-1), definida en Terraform, y los runbooks que usamos en guardia. Lo mantiene Plataforma, pero cualquier persona de ingeniería puede proponer cambios.

## Qué contiene

- `terraform/modulos/`: módulos reutilizables (red, servicio de ECS, RDS, Redis, alarmas).
- `terraform/entornos/staging/` y `terraform/entornos/produccion/`: la configuración de cada entorno. Staging y producción están en cuentas de AWS separadas.
- `terraform/dns/`: zonas y registros de Route 53.
- `runbooks/`: procedimientos para guardias e incidentes.
- `scripts/`: utilidades de operación, como la limpieza de logs o el movimiento de mensajes entre colas.

El estado de Terraform vive en los buckets S3 `teselia-tfstate-prod` y `teselia-tfstate-staging`, con versionado y bloqueo nativo de S3. No copies el estado a tu portátil ni lo edites a mano.

## Convenciones

- Los recursos se llaman `turnos-<entorno>-<componente>`, por ejemplo `turnos-prod-worker`, y llevan las etiquetas obligatorias que se describen en `runbooks/costes-aws.md`.
- Las versiones de Terraform y del proveedor de AWS están fijadas en `versions.tf`. Se actualizan en un PR propio, nunca mezcladas con otro cambio.
- Nada se cambia a mano en la consola de AWS. Si un incidente obliga a hacerlo, quien lo hizo abre un issue en menos de 48 horas para llevar el cambio a Terraform; si no, el siguiente `apply` lo deshará.

## Cómo proponer un cambio

1. Crea una rama con el prefijo `infra/`, por ejemplo `infra/alarma-redis`.
2. Abre un pull request. El CI ejecuta `terraform fmt`, `validate` y `plan` de los dos entornos y deja el plan como comentario en el PR.
3. Pide revisión: hace falta la aprobación de una persona de Plataforma distinta de quien lo escribe. Los cambios en IAM, grupos de seguridad, KMS o Secrets Manager necesitan además la aprobación de Nuria Gil.
4. Tras el merge en main, el CI aplica primero en staging y, si termina sin errores, en producción.

Nadie ejecuta `terraform apply` contra producción desde su portátil. La única excepción es el procedimiento de `runbooks/acceso-emergencia.md`.

Los cambios que puedan cortar el servicio se hacen en una ventana de mantenimiento (`runbooks/mantenimiento-programado.md`).

## Runbooks

Los runbooks nuevos siguen la misma estructura: síntomas, comprobaciones, solución y a quién escalar. Cada uno indica su responsable al principio. Se revisan dos veces al año, en mayo y en noviembre; si al leer uno en guardia ves algo desactualizado, abre un issue con la etiqueta `guardias`.
