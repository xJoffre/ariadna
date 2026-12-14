# Despliegue manual y vuelta atrás

Responsable: Hugo Camps.

Lo normal es desplegar y volver atrás desde el pipeline, como explica `despliegues.md` en el repo turnos. Este runbook es para cuando el pipeline no está disponible (una caída de GitHub Actions, por ejemplo) y no se puede esperar.

## Reglas

- Solo para volver a una versión anterior o para la corrección de un P1 o un P2. Una función nueva espera a que vuelva el pipeline.
- Siempre dos personas de Plataforma: una ejecuta y la otra lee cada comando antes de que se ejecute.
- El aviso en #despliegues se escribe a mano, porque no hay anuncio automático.
- No hay canario: el cambio llega al 100 % del tráfico de golpe. Vigila los errores y la latencia durante al menos 20 minutos después.

## Volver a la versión anterior

1. Mira qué revisión está en marcha y cuáles hay disponibles:

   ```
   aws ecs describe-services --cluster turnos-prod --services turnos-prod-web \
     --query "services[0].taskDefinition"
   aws ecs list-task-definitions --family-prefix turnos-prod-web --sort DESC --max-items 5
   ```

2. Apunta el servicio a la revisión anterior:

   ```
   aws ecs update-service --cluster turnos-prod --service turnos-prod-web \
     --task-definition turnos-prod-web:<revision>
   ```

3. Haz lo mismo con `turnos-prod-worker`. La web y los workers tienen que quedar en la misma versión del código.
4. Espera a `aws ecs wait services-stable --cluster turnos-prod --services turnos-prod-web turnos-prod-worker`. Suele tardar unos 6 minutos.

## Migraciones

Nunca se deshace una migración en caliente con `manage.py migrate <app> <anterior>`. Las migraciones de Turnos son compatibles hacia atrás, así que la versión anterior del código funciona con el esquema nuevo. Si no es así, para y llama a Pablo Herrero antes de seguir.

## Desplegar una corrección sin pipeline

1. Construye la imagen desde el commit ya aprobado en main y súbela a ECR con la etiqueta `manual-AAAAMMDD-<iniciales>`, por ejemplo `manual-20261211-hc`.
2. Registra una revisión nueva de la definición de tarea copiando la actual y cambiando solo la imagen.
3. Sigue los pasos 2 a 4 del apartado anterior con esa revisión.

ECR guarda las últimas 50 imágenes de Turnos; las más antiguas se borran solas. No hagas vuelta atrás a una versión de hace meses sin consultarlo.

## Después

Cuando el pipeline vuelva, lanza un despliegue normal desde main para que todo quede alineado y escribe en #despliegues qué se hizo a mano y por qué.
