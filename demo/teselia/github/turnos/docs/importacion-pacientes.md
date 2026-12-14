# Importación de pacientes: cómo funciona por dentro

Código en `apps/patients/importers/`, un módulo por origen: `csv_importer.py`, `clinic_cloud.py` y `gesden.py`. Lo que se cuenta a las clínicas, y qué hace N1 y qué N2, está en el artículo `importar-pacientes.md` del repo `soporte`.

## Las cuatro fases

1. **Subida.** El archivo va al bucket `turnos-prod-importaciones`, cifrado con KMS; nunca se escribe en el disco del contenedor. Una regla de ciclo de vida borra el original 15 días después de terminar la importación.
2. **Lectura.** El importador convierte cada registro en una fila de `import_rows` con su estado: válida, con errores o posible duplicado. Todavía no se toca la tabla `patients`.
3. **Revisión.** La clínica, o N2 en el caso de Gesden, ve el resumen y confirma.
4. **Escritura.** La tarea `apply_import` inserta en lotes de 1.000 filas con una pausa de 0,2 segundos entre lotes, para que la réplica no se quede atrás. Cada paciente creado guarda el `import_id`; deshacer la importación durante las 48 horas siguientes borra todo lo que lleva ese `import_id`.

Las importaciones van por la cola `default`, con un máximo de una a la vez por clínica y cuatro en total. Las demás esperan en estado «En cola».

## Particularidades de cada origen

**CSV.** Se rechaza un archivo de más de 20.000 filas antes de leerlo entero. Si no es UTF-8 válido, se avisa a la clínica en lugar de adivinar la codificación.

**Clinic Cloud.** El Excel se lee con openpyxl en modo de solo lectura. Las columnas se reconocen por el texto de la cabecera, no por su posición, con la tabla de equivalencias de `clinic_cloud_columns.py`. Si Clinic Cloud cambia el nombre de una columna, la importación falla con «columna desconocida» y basta con añadir el nombre nuevo a esa tabla.

**Gesden.** El .bak es una copia de SQL Server. Desde la consola interna, N2 lanza la tarea de ECS `turnos-prod-gesden-restore`, que levanta un SQL Server efímero, restaura la copia, vuelca pacientes y citas a CSV intermedios y se destruye. Para una clínica de 5.000 pacientes tarda unos 20 minutos. Antes de leer el texto se detecta la codificación, porque las bases de Gesden creadas antes de 2018 están en Windows-1252.

## Teléfonos y duplicados

Los móviles se normalizan a formato E.164 con la librería `phonenumbers`. Un número sin prefijo se interpreta como español (+34), también en las sedes portuguesas; hay un issue abierto para usar el país de la sede. Un paciente es posible duplicado si coinciden el móvil y la fecha de nacimiento, tanto con pacientes que ya existen como dentro del propio archivo.
