# Estrategia de tests

Redactada por Tomás Vidal (QA) con el equipo de Producto. Última revisión: octubre de 2026.

## Qué probamos y con qué

- **Unitarios y de integración**: pytest, pytest-django y factory_boy. Son el grueso, unas 6.400 pruebas. Usan PostgreSQL real en un contenedor, nunca SQLite, porque dependemos de restricciones únicas y tipos propios de PostgreSQL.
- **Contrato de la API**: el esquema OpenAPI de cada pull request se compara con el de main (ver [API v2](api-publica-v2.md)).
- **Extremo a extremo de la web**: Playwright, con 28 flujos críticos (reservar, cancelar, cobrar, devolver, importar pacientes...). Corren cada noche contra staging.
- **App móvil**: Jest para la lógica y Detox para los flujos en simulador.
- **Prueba exploratoria**: Tomás Vidal, antes de cada funcionalidad grande y de cada versión de la app.

## Umbrales del CI

| Qué | Umbral |
|---|---|
| Cobertura de `apps/payments` y `apps/reminders` | 85 % de líneas |
| Cobertura global | 75 % |
| Duración del job de pruebas | menos de 12 minutos |

Un pull request que deja la cobertura por debajo del umbral no pasa. Para no salirnos de tiempo, la suite corre en paralelo con pytest-xdist en 8 procesos.

## Normas

- Toda corrección de un bug llega con una prueba que fallaba antes del arreglo, y el pull request enlaza el issue.
- Ninguna prueba llama a proveedores reales. Stripe, Mensajia, Altavoz SMS, SES, Meta y Google se simulan con respuestas grabadas. Aparte, un job de los lunes llama a los entornos de prueba de cada proveedor para enterarnos pronto si cambian su API.
- Toda tarea de Celery con efectos externos tiene una prueba que la ejecuta dos veces seguidas y comprueba que el efecto ocurre una sola vez. Es la lección de INC-2026-09.
- Las consultas de los informes deben ir a la réplica. Tras INC-2026-12 estamos añadiendo una prueba que falla si un informe toca la base principal.
- Las fechas se congelan con `time-machine`. Ninguna prueba depende de la hora real ni de la zona horaria de quien la ejecuta.
- Un test inestable se marca con `@pytest.mark.quarantine`, se abre un issue con la etiqueta deuda-tecnica y hay 10 días laborables para arreglarlo o borrarlo. En cuarentena no cuenta para el CI, así que no puede quedarse ahí para siempre.
