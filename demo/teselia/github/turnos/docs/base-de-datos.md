# Base de datos

La base de datos de producción es PostgreSQL 16 con una réplica de solo lectura para informes. Nadie consulta la base principal directamente para análisis: se usa la réplica.

Se hace una copia de seguridad completa cada noche y se guardan durante 35 días. Una vez por trimestre, Plataforma restaura una copia en un entorno aislado para comprobar que funciona.

Las migraciones deben poder aplicarse sin parar el servicio: primero se añade, luego se migra el código y al final se borra lo viejo en otro despliegue.
