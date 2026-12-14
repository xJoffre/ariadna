# Escalar servicios de ECS

Responsable: Hugo Camps.

Turnos corre en el clúster de ECS Fargate `turnos-prod`. En condiciones normales no hay que tocar nada: el autoescalado se encarga. Este runbook explica los límites y cómo saltárselos durante un incidente.

## Límites actuales

| Servicio | Tamaño de tarea | Mínimo | Máximo | Regla |
|---|---|---|---|---|
| `turnos-prod-web` | 1 vCPU, 2 GB | 4 | 16 | CPU media al 60 % |
| `turnos-prod-worker` | 0,5 vCPU, 1 GB | 3 | 12 | 800 mensajes pendientes por worker |
| `turnos-prod-pgbouncer` | 0,5 vCPU, 1 GB | 2 | 2 | Fijo, sin autoescalado |

## Escalado programado

Las clínicas abren a las 8:00 y el lunes por la mañana es el pico de la semana. Por eso, de lunes a viernes a las 7:30 (hora de Madrid) el mínimo de la web sube a 8 tareas, y a las 21:00 vuelve a 4. El autoescalado tarda unos 5 minutos en reaccionar a una subida brusca, y así no se nota.

## Escalar a mano durante un incidente

Cambiar solo el número deseado de tareas no basta: el autoescalado lo devolverá a lo que diga su regla. Sube el mínimo:

```
aws application-autoscaling register-scalable-target \
  --service-namespace ecs \
  --resource-id service/turnos-prod/turnos-prod-web \
  --scalable-dimension ecs:service:DesiredCount \
  --min-capacity 10 --max-capacity 16
```

Para los workers, cambia `turnos-prod-web` por `turnos-prod-worker`.

Es un cambio fuera de Terraform. Anótalo en el hilo del incidente y, cuando pase, abre el issue que pide el README para devolver los valores o llevarlos a `terraform/entornos/produccion/ecs.tf`.

## Antes de pasar del máximo

- La web por encima de 16 tareas: comprueba antes en PgBouncer que `cl_waiting` está a cero (ver `pgbouncer-conexiones.md`). Más tareas web no arreglan una base de datos saturada, la empeoran.
- Los workers por encima de 12: más workers envían más SMS por minuto, y Mensajia nos limita a 50 mensajes por segundo. Si el atasco es del proveedor, no ganas nada.
- PgBouncer no se escala sin hablar con Pablo Herrero: cada tarea nueva abre su propio pool contra PostgreSQL.

Si tienes dudas sobre si escalar, escala la web: es lo más barato de deshacer.
