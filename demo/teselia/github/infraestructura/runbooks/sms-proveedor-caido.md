# Proveedor de SMS caído

Responsables: Hugo Camps (Plataforma) y Elena Roca (Producto).

Mensajia es nuestro proveedor principal de SMS y Altavoz SMS el de respaldo. Desde agosto de 2026 la conmutación entre los dos es automática. Fue la acción principal de INC-2026-07, cuando Mensajia dejó de entregar en Portugal durante 5 horas y nadie cambió de proveedor porque había que hacerlo a mano.

## Cómo funciona la conmutación

- Turnos mide por separado España y Portugal, porque los fallos de un proveedor suelen afectar a un solo país.
- Si en una ventana de 10 minutos más del 15 % de los SMS de un país fallan o no reciben confirmación de entrega, ese país pasa a Altavoz SMS. El otro país sigue con Mensajia.
- Al conmutar, Turnos abre una alerta p2 en PagerDuty y publica un aviso en #incidentes.
- Los SMS que fallaron antes de conmutar se reintentan por Altavoz, salvo los de citas que empiezan en menos de 2 horas: esos se descartan para no avisar a un paciente cuando ya va de camino.
- La vuelta a Mensajia no es automática.

## Qué hacer cuando salta

1. Abre el panel de CloudWatch `turnos-sms` y confirma qué país ha conmutado y que la métrica `sms_entregados` de Altavoz sube.
2. Abre un caso de prioridad alta en el portal de soporte de Mensajia y pega la referencia en el hilo de #incidentes.
3. Avisa a soporte (#clinicas) de que puede haber recordatorios retrasados en ese país durante la última media hora.
4. Cuando Mensajia confirme la solución y sus pruebas de entrega lleven al menos 60 minutos bien, vuelve a Mensajia:
   `python manage.py sms_restablecer --pais pt` (o `es`).

## Forzar un proveedor a mano

Para mantenimientos de Mensajia o pruebas, hay dos switches de django-waffle: `sms_forzar_altavoz_es` y `sms_forzar_altavoz_pt`. Mientras están activos, la conmutación automática no actúa en ese país. Acuérdate de desactivarlos.

## Coste

Altavoz SMS nos cobra aproximadamente un 40 % más por mensaje que Mensajia. Una conmutación de unas horas no se nota, pero dejar un país en Altavoz una semana por olvido sí aparece en la factura. Por eso quien está de guardia revisa al empezar su semana que ningún país sigue conmutado.
