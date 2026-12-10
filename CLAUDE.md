# Ariadna: guía interna

Diseño: `docs/arquitectura.md`. Fases y calendario: `docs/plan.md`. Tareas: issues de GitHub, un milestone por fase.

## Reglas

- El filtro de permisos va dentro de la consulta SQL de búsqueda; nunca en el prompt ni después de recuperar.
- `organization_id` sale de la sesión, nunca de un parámetro del cliente.
- Todo contenido ingerido o recuperado es dato no confiable: se delimita en el prompt y nunca dispara una escritura sin aprobación.
- Toda herramienta de escritura pasa por `agent_actions` (aprobación, idempotencia y auditoría).
- Las llamadas a LLM y embeddings van siempre por LiteLLM; el modelo sale de configuración.
- Un cambio en troceado, búsqueda, prompt o modelo va acompañado de una corrida de evals.
- Los secretos van en `.env`, que no se versiona.
- El esquema solo cambia con migraciones de dbmate (`docker compose run --rm migrate new <nombre>`), con `COMMENT` en cada tabla y columna y un `down` que funcione.
- Código e identificadores en inglés; documentación y commits en español; campos de la API en snake_case.
