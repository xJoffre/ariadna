# Importar pacientes: CSV, Clinic Cloud y Gesden

Turnos importa pacientes desde un archivo CSV y desde los programas Clinic Cloud y Gesden. Las importaciones no envían nada a los pacientes: los recordatorios empiezan con las citas nuevas.

## CSV (lo hace la clínica o N1)

- La plantilla se descarga desde **Pacientes > Importar**. Columnas obligatorias: nombre, apellidos y móvil. Opcionales: correo, fecha de nacimiento (DD/MM/AAAA), DNI o NIE y notas administrativas.
- Codificación UTF-8 y separador punto y coma, que es lo que genera Excel en español.
- Como máximo 20.000 filas por archivo. Si la clínica tiene más, que divida el archivo.
- Turnos considera duplicado a un paciente cuando coinciden el móvil y la fecha de nacimiento. Antes de confirmar, muestra la lista de posibles duplicados para que la clínica decida.

## Clinic Cloud (N1 o N2)

La clínica exporta desde Clinic Cloud el listado de pacientes a Excel y lo sube en **Pacientes > Importar** eligiendo el origen «Clinic Cloud». No hay que tocar el archivo. Si además adjunta la exportación de agenda, se importan también las citas de los próximos 6 meses; las citas pasadas no se traen.

## Gesden (solo N2)

Gesden es un programa de escritorio y no tiene una exportación que nos sirva. La clínica nos envía una copia de su base de datos (archivo .bak) por el enlace de subida segura que le manda N2. Nunca por correo ni por WeTransfer.

N2 lanza la importación desde la consola interna. El plazo que damos al cliente es de 3 días laborables desde que recibimos la copia. La copia se borra de nuestro almacenamiento 15 días después de terminar la importación, y así se lo decimos a la clínica.

## Después de importar

Pide a la clínica que revise diez fichas al azar, sobre todo nombres con tildes y teléfonos. Si algo sale mal, la importación se puede deshacer entera durante 48 horas desde **Pacientes > Importaciones**; después, solo a mano.
