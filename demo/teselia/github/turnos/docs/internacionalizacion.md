# Internacionalización: español y portugués

Turnos está traducido al castellano, catalán, euskera y portugués de Portugal. Castellano y portugués son los idiomas de nuestros dos mercados y los únicos que bloquean una publicación si falta una traducción. En catalán y euskera, una cadena sin traducir se muestra en castellano.

## Textos de la web

- Todo texto visible pasa por `gettext` o `{% translate %}`. El texto original (`msgid`) se escribe en castellano.
- Los catálogos están en `locale/<idioma>/LC_MESSAGES/django.po`. Ojo con el código: en Django, `pt` es el portugués de Portugal y `pt-br` el de Brasil, que no usamos.
- `make messages` regenera los catálogos. En el CI, `make messages-check` falla si hay cadenas sin traducir o marcadas como `fuzzy` en `es` o en `pt`.

## Textos de la app móvil

En `mobile/src/i18n/`, un JSON por idioma (`es.json`, `pt-PT.json`, `ca.json`, `eu.json`). Un script del CI comprueba que `pt-PT.json` tiene las mismas claves que `es.json`.

## Quién traduce

El portugués lo traduce una traductora autónoma de Oporto, con un plazo de 3 días laborables; pídelo en cuanto el texto esté cerrado, no el día antes de publicar. Beatriz Ruano revisa los términos de producto. El glosario está en `locale/pt/GLOSARIO.md`: cita es «marcação», recordatorio es «lembrete», móvil es «telemóvel» y sede es «unidade». Catalán y euskera los traduce una agencia dos veces al trimestre.

## Lo que no es traducir

- **Idioma de la interfaz.** El del perfil del usuario; si no lo ha elegido, el de `Accept-Language`; si no, el de la sede.
- **Idioma de los recordatorios.** El del paciente (`patients.language`) y, si está vacío, el de la sede.
- **Hora.** Siempre la de la sede, nunca la del usuario que mira la pantalla: una recepcionista de Valencia que gestiona la agenda de Oporto ve las citas en hora de Lisboa, con la zona indicada junto a la hora.
- **Documentos de identidad.** DNI o NIE en las sedes españolas, NIF de 9 dígitos en las portuguesas. El validador depende del país de la sede.
- **Festivos.** Cada noviembre se cargan los nacionales del año siguiente de los dos países con `./manage.py load_holidays 2027`. Los autonómicos, municipales y locales los añade cada clínica.
- **Teléfonos.** Un número sin prefijo se interpreta como español. Mientras no se resuelva el issue abierto, las clínicas portuguesas tienen que escribir el +351.

## Antes de pedir revisión

Haz una pasada por la pantalla con el idioma en portugués. Los textos en portugués suelen ser más largos que en castellano y los botones estrechos se cortan.
