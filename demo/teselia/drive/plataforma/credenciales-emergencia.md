+++
title = "Procedimiento de credenciales de emergencia"
access = ["plataforma"]
+++

# Procedimiento de credenciales de emergencia

Versión 3. Dueña del procedimiento: Nuria Gil. Última revisión: 7 de octubre de 2026.

Este documento explica cómo se usan las credenciales de emergencia, las de «romper el cristal». No contiene ninguna contraseña, código ni clave. Si alguna vez ves un secreto pegado aquí, bórralo y avisa a Nuria Gil.

## Qué hay en el sobre

Un sobre cerrado con un precinto numerado, que guarda:

- la llave de seguridad física y las instrucciones de acceso a la cuenta raíz de AWS;
- los códigos de recuperación de la cuenta de administración de PagerDuty y del registrador del dominio turnos.example;
- la clave de la bóveda de emergencia del gestor de contraseñas corporativo.

## Quién lo custodia

- El sobre está en la caja fuerte del despacho de dirección, en la oficina de la calle Colón 12.
- Custodia principal: Lucía Ferrer. Suplente: Marta Ruiz. Solo ellas dos conocen la combinación.
- Hay un segundo sobre igual en una caja de seguridad bancaria a nombre de Andrés Molina, por si no se pudiera entrar en la oficina.

## Cuándo se puede abrir

Solo si se cumplen las dos condiciones:

1. Hay un incidente P1 declarado en #incidentes.
2. Las vías normales de acceso no funcionan: inicio de sesión único caído, cuentas bloqueadas o una persona clave ilocalizable.

## Cómo se abre

1. Quien lo necesita lo pide en #incidentes y llama a una de las dos custodias.
2. El sobre se abre siempre entre dos personas de Plataforma: una usa las credenciales y la otra anota en el registro la hora, el número de precinto y cada paso.
3. Todo acceso con la cuenta raíz de AWS queda en CloudTrail y genera un aviso automático en #plataforma.
4. En las 24 horas siguientes al cierre del incidente se cambian todas las credenciales usadas, y Nuria prepara un sobre nuevo con otro precinto.

## Auditoría

- En la primera semana de cada trimestre, Nuria Gil y una de las custodias comprueban que el precinto está intacto y que su número coincide con el del registro. El resultado se anota en el registro y se comenta en la reunión semanal de Plataforma.
- Una vez al año se hace un simulacro completo con un sobre de prueba, sin credenciales reales. El de 2026 fue el 9 de junio y llevó 22 minutos desde la llamada hasta el primer acceso.
- Desde 2022 el sobre se ha abierto de verdad dos veces, ninguna en 2026.
