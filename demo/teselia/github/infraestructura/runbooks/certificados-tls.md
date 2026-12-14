# Certificados TLS

Responsable: Nuria Gil. Decisión aprobada por Marta Ruiz el 12 de noviembre de 2026, tras INC-2026-11.

## Contexto

El 5 de noviembre caducó el certificado de api.turnos.example y durante 18 minutos la app móvil y las integraciones no pudieron conectar. El certificado estaba en AWS Certificate Manager (ACM) con validación por DNS: ACM lo renueva solo, pero para hacerlo necesita encontrar en Route 53 el registro CNAME de validación. Ese registro desapareció en un cambio de DNS hecho a mano semanas antes y ACM dejó de poder renovar sin que nadie se enterase.

## Decisión

1. Todos los certificados públicos se emiten en ACM con validación por DNS. No usamos certificados importados ni renovaciones manuales en ningún servidor.
2. El registro de validación se declara en Terraform en el mismo módulo que el certificado y lleva `lifecycle { prevent_destroy = true }`, de forma que un plan que intente borrarlo falla.
3. Hay una alarma sobre la métrica `DaysToExpiry` de ACM para cada certificado: p2 cuando quedan 30 días y p1 cuando quedan 7. ACM renueva mucho antes de esos plazos, así que cualquiera de las dos alarmas significa que la renovación automática ha fallado.
4. Además, una comprobación externa diaria revisa los certificados que sirven los dominios públicos, por si fallase la propia métrica.

## Si salta la alarma

1. En la consola de ACM, abre el certificado y mira el estado de renovación. Si aparece `PENDING_VALIDATION`, falta el registro de validación.
2. Copia el nombre y el valor del CNAME que pide ACM y compáralos con Route 53: `dig +short CNAME <nombre-del-registro>`.
3. Si falta o no coincide, recréalo con un PR en `terraform/dns/` (ver `dns-route53.md`). No lo crees en la consola.
4. ACM suele validar en menos de 30 minutos después de que el registro aparezca. Comprueba que el estado pasa a `SUCCESS` y que el certificado nuevo tiene otra fecha de caducidad.
5. Si queda menos de un día y ACM no valida, avisa a Nuria Gil: se puede emitir un certificado nuevo y cambiarlo en el balanceador.

## Consecuencias

Cualquier PR que toque un certificado o su registro de validación necesita la revisión de Nuria Gil, igual que los cambios de IAM.
