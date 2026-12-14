+++
title = "Preparar el salto a Django 6.2 LTS"
labels = ["deuda-tecnica", "dependencias"]
state = "open"
+++

Estamos en Django 5.2 LTS, con soporte hasta abril de 2028. La siguiente LTS, la 6.2, sale en abril de 2027. Según `docs/gestion-dependencias.md`, solo usamos LTS, así que Renovate no nos propondrá ni la 6.0 ni la 6.1.

Para que el salto no sea una sorpresa:

- [ ] Job del CI `django-next`, que no bloquea, con la suite contra la última versión publicada de Django y los avisos de obsolescencia tratados como errores.
- [ ] Ir corrigiendo esos avisos en pull requests pequeños.
- [ ] Comprobar que django-waffle, django-otp, drf-spectacular y pytest-django tienen versión compatible.
- [ ] Probar la migración en una base de prueba con la copia anonimizada.

Objetivo: migrar en septiembre de 2027, cuando ya haya salido la 6.2.1. Responsable: Hugo Camps.
