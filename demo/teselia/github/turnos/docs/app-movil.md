# App móvil: cómo se publica

La app de pacientes está en `mobile/`, en React Native con TypeScript, y usa la misma API v2 que la web. Responsable: Lola Méndez. Funciona en iOS 16 y Android 10 o superiores. En el tercer trimestre de 2027 la sustituirá la nueva app de pacientes de la hoja de ruta; mientras tanto, este es el proceso.

## Ritmo

Una versión cada dos semanas, al cierre del sprint. Las versiones siguen el esquema 4.x; la última publicada es la 4.12. No usamos actualizaciones por aire: todo pasa por las tiendas.

## Procedimiento

1. **Lunes.** Se corta la rama `release/mobile-4.x` desde main y se sube el número de versión.
2. **Lunes y martes.** Tomás Vidal hace la prueba manual en los móviles del laboratorio (dos iPhone y tres Android de gama baja y media) con la lista de `mobile/QA.md`. Las pruebas de Detox tienen que estar en verde.
3. **Martes antes de las 12:00.** GitHub Actions compila y sube los binarios a App Store Connect y a Google Play Console. Los envía a revisión Lola Méndez o, si no está, Hugo Camps.
4. **Publicación escalonada.** En iOS, la publicación por fases de Apple (7 días). En Google Play, 20 % el primer día, 50 % el segundo y 100 % el tercero, siempre que la tasa de cierres inesperados no pase del 0,5 %. Si la pasa, se detiene el despliegue desde la consola y se avisa en #producto.
5. **Anuncio.** Notas de la versión en #producto, con los issues que cierra.

## Actualización obligatoria

Si una versión antigua tiene un fallo grave, la API puede exigir una versión mínima con la cabecera `X-Min-App-Version`; la app que esté por debajo muestra una pantalla que obliga a actualizar. Se cambia desde la consola interna y necesita el visto bueno de Diego Salas, porque deja sin app a quien no actualice.

## Notificaciones

Los avisos push salen de `apps/reminders` a través de Firebase Cloud Messaging (Android) y APNs (iOS). No sustituyen a los recordatorios por SMS o correo, que salen siempre.

## Certificados de firma

El certificado de distribución de Apple y el almacén de claves de Android están en 1Password, en la bóveda de Producto, y nunca se suben al repo. El certificado de Apple caduca cada año: el actual vence el 14 de abril de 2027 y Lola tiene el aviso puesto un mes antes. Si caduca, no se puede publicar ninguna versión de iOS hasta renovarlo.
