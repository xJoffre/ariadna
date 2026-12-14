# Feature flags con django-waffle

django-waffle nos permite activar una funcionalidad por clínica o por porcentaje sin desplegar. Se gestionan desde la consola interna, en el apartado **Waffle**. Esta guía dice qué usar y cuándo borrarlo.

## Qué tipo usar

- **Flag**: se evalúa en cada petición. Es lo normal para una funcionalidad nueva. Tenemos un modelo propio, `ClinicFlag`, que añade la lista de clínicas en las que está activo, porque casi siempre pilotamos por clínica y no por usuario.
- **Switch**: encendido o apagado para todos. Lo usamos para interruptores de emergencia que se activan desde un runbook.
- **Sample**: no lo usamos.

## Reglas

1. Nombre en español, en snake_case y empezando por el área: `recordatorios_whatsapp`, `pagos_al_reservar`.
2. La descripción sigue la plantilla de abajo. Un flag sin dueño no se aprueba en revisión.
3. Cuando un flag lleva 90 días activo para todas las clínicas, se borra: primero el código que lo consulta y, en el despliegue siguiente, el registro. El primer lunes de cada mes Hugo Camps repasa la lista y abre los issues de limpieza con la etiqueta deuda-tecnica.
4. Los switches de emergencia no caducan, pero se prueban en staging una vez por trimestre.
5. Un flag nunca protege una migración: el esquema tiene que funcionar con el flag encendido y apagado.
6. En los tests se usan `override_flag` y `override_switch` de `waffle.testutils`, y se prueban los dos estados.

## Plantilla de descripción

```
Dueño: <persona>
Issue: #<número>
Piloto: <clínicas y fecha>
Retirada prevista: <fecha>
```

## Estado en diciembre de 2026

| Nombre | Tipo | Estado | Dueño |
|---|---|---|---|
| `recordatorios_whatsapp` | Flag | Solo equipo interno; piloto con 12 clínicas desde el 18 de enero de 2027 | Elena Roca |
| `recordatorios_confirmar_un_clic` | Flag | En desarrollo | Elena Roca |
| `pagos_al_reservar` | Flag | En desarrollo | Javier Ortega |
| `informes_pausados` | Switch | Apagado; emergencia | Pablo Herrero |
| `sms_forzar_altavoz_es` y `sms_forzar_altavoz_pt` | Switch | Apagados; emergencia | Hugo Camps |

Para activar un flag en local: `./manage.py waffle_flag recordatorios_whatsapp --everyone --create`.
