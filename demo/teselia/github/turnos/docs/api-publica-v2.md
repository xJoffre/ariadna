# API pública v2

La API REST de Turnos vive en `https://api.turnos.example/api/v2/`. La usan la web, la app de pacientes y las integraciones que algunas clínicas programan contra sus propios sistemas. El código está en `apps/api`.

## Versionado

- La versión va en la ruta. Dentro de v2 solo se hacen cambios compatibles: añadir endpoints, campos en las respuestas o parámetros opcionales.
- Quitar o renombrar un campo, cambiar su tipo o endurecer una validación es un cambio incompatible y obliga a abrir v3. No hay planes de v3 para 2027.
- Un endpoint que se va a retirar se marca con las cabeceras `Deprecation` y `Sunset`, y se avisa a las clínicas integradoras con al menos 6 meses de antelación.
- La v1 se apagó el 30 de junio de 2025. Las peticiones a `/api/v1/` reciben un 410.

## Autenticación

La web y la app usan los tokens descritos en [autenticación](autenticacion.md). Las integraciones usan claves de API que crea un administrador de la clínica en **Ajustes > Integraciones**. Cada clave pertenece a una sola clínica, se envía en `Authorization: Bearer` y tiene los permisos del rol Solo lectura, salvo que el administrador marque «Permitir escritura».

## Límites de peticiones

| Cliente | Límite |
|---|---|
| Clave de API de una clínica | 300 peticiones por minuto |
| Paciente en la app móvil | 60 peticiones por minuto |

Al pasarse, la API responde 429 con la cabecera `Retry-After` en segundos. Los contadores están en Redis con ventana deslizante. Hay un issue abierto para subir el límite a las clínicas del plan Red.

## Paginación, formato y errores

- Los listados usan cursor (`?cursor=`). Devuelven 50 elementos por defecto y como máximo 200 con `?page_size=`.
- Campos en snake_case. Fechas en ISO 8601, siempre con zona horaria: hay sedes en la península, en Canarias y en Portugal.
- Los errores tienen siempre la misma forma: `{"error": {"code": "slot_taken", "message": "...", "field": "start_at"}}`. El `code` es estable y es lo que deben comprobar los clientes; el `message` puede cambiar.
- Cada respuesta lleva la cabecera `X-Request-Id`. Pídesela a quien reporte un fallo: con ella se encuentra la petición en los logs.

## Esquema

El esquema OpenAPI se genera con drf-spectacular y se publica en `/api/v2/schema/`. Un job de CI compara el esquema de cada pull request con el de main y falla si detecta un cambio incompatible, salvo que el pull request lleve la etiqueta `api-breaking` y la aprobación de Diego Salas.
