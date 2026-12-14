# Rotación de secretos

Responsable: Nuria Gil.

Todos los secretos de producción están en AWS Secrets Manager con el nombre `prod/turnos/<nombre>`. Las tareas de ECS los leen al arrancar. Nunca van escritos en la definición de tarea, en variables de entorno del repositorio ni en este repo.

## Calendario

| Secreto | Cada cuánto | Cómo |
|---|---|---|
| `prod/turnos/db-app` (PostgreSQL) | 30 días | Automática, con función Lambda |
| `prod/turnos/django-secret-key` | 180 días | Manual |
| `prod/turnos/stripe` | 180 días | Manual, junto a Javier Ortega |
| `prod/turnos/mensajia` y `prod/turnos/altavoz` | 365 días | Manual |

Nuria Gil revisa el calendario cada trimestre y abre un issue con la etiqueta `seguridad` por cada secreto que toque rotar.

## Rotación automática de la base de datos

Usa la estrategia de usuarios alternos: existen `turnos_app_a` y `turnos_app_b`, y en cada rotación la Lambda cambia la contraseña del usuario que no está en uso y lo marca como actual. Las conexiones abiertas siguen funcionando con el otro usuario. Al terminar, la Lambda fuerza un despliegue nuevo de PgBouncer para que coja la credencial actual. Si la rotación falla, Secrets Manager deja el secreto como estaba y la alarma `turnos-prod-secretos-rotacion-p3` avisa en #plataforma.

## Rotación manual

1. Genera la credencial nueva en el proveedor sin revocar la antigua, si el proveedor lo permite.
2. Guárdala: `aws secretsmanager put-secret-value --secret-id prod/turnos/<nombre> --secret-string file://nuevo.json` y borra el fichero local al terminar.
3. Fuerza un despliegue nuevo de los servicios que usan el secreto (`turnos-prod-web` y `turnos-prod-worker` casi siempre).
4. Vigila los logs durante 30 minutos buscando errores de autenticación con ese proveedor.
5. Revoca la credencial antigua en el proveedor.
6. Cierra el issue de la rotación indicando la fecha y quién la hizo.

La clave secreta de Django es un caso especial: al cambiarla se cierran todas las sesiones abiertas. Rótala en la ventana de mantenimiento o avisa antes a soporte.

## Si un secreto se filtra

Si un secreto aparece en un log, un commit, un ticket de Zendesk o un mensaje de Slack, se rota en ese momento, sin esperar al calendario. Avisa a Nuria Gil y a seguridad@teselia.example y borra el mensaje donde apareció. Que el repositorio sea privado no cambia nada.
