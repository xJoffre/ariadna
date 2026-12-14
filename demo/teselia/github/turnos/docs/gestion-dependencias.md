# Gestión de dependencias

Responsable: Hugo Camps.

Las dependencias de Python están declaradas en `pyproject.toml` y fijadas en `uv.lock`; las de la app, en `mobile/package-lock.json`. Nadie actualiza a mano lo que Renovate puede actualizar por su cuenta: así cada subida tiene su pull request, su CI y su revisión.

## Cómo está configurado Renovate

La configuración está en `renovate.json`.

- Abre los pull requests los lunes antes de las 7:00, hora de Madrid, para que estén listos al empezar la semana.
- Agrupa los parches y las versiones menores en un pull request semanal por ecosistema: `python-menores` y `mobile-menores`. Las versiones mayores van de una en una.
- No propone una versión hasta que lleva 3 días publicada (`minimumReleaseAge`). Es nuestra defensa frente a paquetes comprometidos o retirados a las pocas horas.
- Como mucho 6 pull requests suyos abiertos a la vez.
- Hace el merge por su cuenta, con el CI en verde, solo en los parches de herramientas de desarrollo: pytest, Ruff, mypy y paquetes de tipos. Nunca en Django, Celery, el SDK de Stripe, psycopg ni nada de la app móvil.

## Quién revisa

Quien está esa semana de guardia de CI revisa los pull requests de Renovate antes del miércoles. Si una subida rompe algo, la cierra con un comentario y abre un issue con la etiqueta `dependencias`.

## Ventanas de actualización

| Tipo | Cuándo se fusiona |
|---|---|
| Parches y menores | De lunes a miércoles, para que haya días laborables de margen antes del fin de semana |
| Mayores | Solo martes o miércoles, con issue propio y aviso en #despliegues |
| Alertas de seguridad | Cualquier día laborable, respetando las reglas de [despliegues](despliegues.md). Críticas en 48 horas; altas, en 7 días |
| Congelación de fin de año | Del 18 de diciembre al 7 de enero Renovate está en pausa; solo entran alertas de seguridad |

## Lo que no se sube a ciegas

- **Django**: solo versiones LTS. Estamos en la 5.2; la siguiente LTS, la 6.2, sale en abril de 2027. Renovate tiene `allowedVersions` para no proponer 6.0 ni 6.1. El salto tiene su propio issue.
- **React Native**: una subida mayor cada seis meses, en enero y en julio. La hace Lola Méndez en una rama aparte, porque arrastra cambios en la parte nativa de iOS y Android.
- **PostgreSQL y Redis** no pasan por Renovate en este repo: sus versiones las fija Plataforma en Terraform, en el repo `infraestructura`.
