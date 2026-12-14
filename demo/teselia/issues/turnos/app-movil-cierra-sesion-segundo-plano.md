+++
title = "La app cierra la sesión del paciente al volver de segundo plano"
labels = ["bug", "app-movil"]
state = "closed"
+++

Desde la versión 4.10, algunos pacientes tienen que volver a pedir el código por SMS al abrir la app después de un rato sin usarla. Los logs de la API muestran unos 900 eventos `refresh_token_reuse_detected` al día, cuando antes eran casi cero.

**Causa:** al volver de segundo plano, la pantalla de inicio lanza dos peticiones a la vez. Las dos reciben 401 porque el token de acceso, de 15 minutos, ha caducado, y las dos intentan renovarlo con el mismo token de refresco. La segunda cuenta como reutilización y la API revoca todos los tokens del paciente, tal como debe hacer.

**Esperado:** una sola renovación y ninguna sesión cerrada.

---

Lola Méndez cambió la app para que la renovación sea única: si hay una en curso, las demás peticiones esperan a que termine y reutilizan el token nuevo. La API no se ha tocado; la detección de reutilización sigue igual. Publicado en la 4.11. Los eventos bajaron a menos de 10 al día. Cerrado.
