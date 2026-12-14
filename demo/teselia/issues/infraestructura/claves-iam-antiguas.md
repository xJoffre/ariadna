+++
title = "Eliminar claves de acceso de IAM con más de 90 días"
labels = ["seguridad"]
state = "closed"
+++

Security Hub marca tres usuarios de IAM con claves de acceso de más de 90 días en la cuenta de producción:

- `ci-legacy`, del pipeline que usábamos antes de GitHub Actions (clave de 2021).
- `backup-script`, de un script antiguo de exportación a S3.
- `sergio-cli`, que Sergio usaba para sacar informes de costes desde su portátil.

Desde que usamos IAM Identity Center nadie debería tener claves permanentes: el CI se autentica con OIDC de GitHub y las personas obtienen credenciales temporales al iniciar sesión.

— Nuria

**Resuelto.** Según el último uso registrado, `ci-legacy` y `backup-script` llevaban más de 200 días sin utilizarse; los hemos borrado. `sergio-cli` se ha sustituido por un perfil de Identity Center con permisos de solo lectura sobre facturación. Además hemos activado la regla de AWS Config `access-keys-rotated` con un máximo de 90 días, que avisa a Nuria si vuelve a aparecer una clave antigua.
