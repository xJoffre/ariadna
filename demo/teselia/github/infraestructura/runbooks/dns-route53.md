# DNS en Route 53

Responsable: Nuria Gil.

## Zonas

- `turnos.example` (pública): la web, la API (`api.turnos.example`), la app y la página de estado.
- `teselia.example` (pública): la web corporativa y el correo de la empresa.
- `prod.internal` (privada, solo visible dentro de la VPC de producción): nombres internos como `pgbouncer.prod.internal` y `redis.prod.internal`.

Los dos dominios públicos están registrados en Route 53 con renovación automática y bloqueo de transferencia. `turnos.example` caduca el 14 de abril de 2028; cada enero Sergio Navarro comprueba que la renovación automática de los dos sigue activa.

## Cómo se cambia un registro

Todos los registros están en `terraform/dns/`. Un cambio de DNS es un PR como cualquier otro.

Desde INC-2026-11, la consola de Route 53 es de solo lectura: una política de IAM impide modificar registros a todos los roles excepto al del CI y al de acceso de emergencia. Aquel incidente empezó con una limpieza de registros hecha a mano que se llevó por delante el registro de validación de un certificado (ver `certificados-tls.md`).

## Registros que no se tocan

- Los de validación de ACM, cuyo nombre empieza por un guion bajo seguido de una cadena aleatoria.
- Los de Amazon SES en `turnos.example`: los tres CNAME de DKIM (`._domainkey`), el registro SPF y el de DMARC. Sin ellos, los recordatorios por correo acaban en la carpeta de spam de los pacientes.

Si un PR los modifica o los borra, el plan de Terraform lo deja ver: revísalo con calma antes de aprobar.

## TTL

- Por defecto, 300 segundos.
- Antes de una migración que cambie a dónde apunta un nombre, baja su TTL a 60 segundos al menos 24 horas antes. Haz el cambio, comprueba y vuelve a subir el TTL al día siguiente.

## Comprobar un cambio

```
dig +short api.turnos.example
dig +short api.turnos.example @8.8.8.8
dig NS turnos.example
```

La primera consulta usa tu resolutor, la segunda uno público. Si dan respuestas distintas, todavía hay cachés con el valor viejo; espera lo que marque el TTL antes de dar el cambio por hecho.
