+++
title = "Red Fisio Levante: los usuarios de la sede de Elche vuelven a la pantalla de inicio al entrar con Google"
labels = ["escalado", "n3", "autenticacion"]
state = "closed"
+++

**Clínica:** Red Fisio Levante (Alicante), plan Red. Ticket de Zendesk #49860. Activaron el inicio de sesión con Google el 9 de octubre.

**Qué pasa:** los 5 usuarios de la sede de Elche eligen su cuenta de Google y Turnos los devuelve a la pantalla de inicio, sin ningún mensaje de error. Lo intentan otra vez y se repite. Los usuarios del resto de sedes entran sin problema. Como el periodo de transición no ha terminado, de momento siguen entrando con contraseña.

**Diferencia que hemos visto:** los de Elche tienen correo `@elche.redfisiolevante.example`; el resto, `@redfisiolevante.example`.

**Código de error:** no hay pantalla de error. Con las herramientas del navegador vimos el identificador de petición 7c1e04b9-2a en la redirección.

---

El correo de Elche es un dominio secundario de su Google Workspace que no estaba añadido en Turnos. Turnos rechazaba el inicio de sesión pero, en vez de explicarlo, volvía a la pantalla de inicio. Ahora muestra «Dominio no autorizado para esta clínica». La clínica añadió el dominio con su registro TXT el 15 de octubre y los cinco usuarios entran con Google. Cerrado.
