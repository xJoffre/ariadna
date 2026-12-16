# Ariadna

Asistente de conocimiento interno para equipos. Responde preguntas sobre los documentos de la empresa (GitHub y Google Drive) respetando los permisos que cada persona tiene en el origen, y ejecuta acciones (abrir un issue, publicar en Slack) solo con aprobación humana.

## Qué resuelve

Los asistentes RAG de empresa suelen fallar en producción por tres motivos: pierden los permisos al indexar (=> un empleado lee lo que no debería), obedecen instrucciones escondidas en los documentos (prompt injection indirecta) y nadie mide si responden bien. Ariadna está construida alrededor de esos tres problemas.

## Capacidades

- **Permisos del origen:** cada fragmento indexado conserva los permisos de su documento, y el filtro se aplica dentro de la búsqueda, nunca en el prompt.
- **Multiorganización:** cada organización está aislada en la base de datos (Row Level Security).
- **Índice al día:** sincronización incremental por webhooks y reconciliación periódica.
- **Búsqueda híbrida:** texto completo y vectores con reranking; cada respuesta cita sus fuentes.
- **Agente con límites:** resuelve preguntas de varios pasos con tope de pasos y de tiempo; las escrituras esperan aprobación y quedan auditadas.
- **Evals en CI:** dataset de referencia y batería de ataques (fugas entre usuarios y organizaciones, inyección) que bloquean el merge si fallan.
- **Servidor MCP:** la búsqueda con permisos también está disponible para otros agentes.
- **Proveedor intercambiable:** Anthropic, OpenAI u Ollama por configuración.

## Stack

Python y FastAPI, Next.js, PostgreSQL (pgvector y búsqueda de texto completo), LiteLLM, OpenTelemetry y Docker.

## Estado

En planificación; el desarrollo arranca el 14 de diciembre de 2026.

## Arranque local

Requiere Docker. Copia `.env.example` a `.env`, define `POSTGRES_PASSWORD` y ejecuta `docker compose up --build` => la web queda en http://localhost:3000 y la API en http://localhost:8000 (salud en `/health`).

Los modelos de lenguaje salen de `CHAT_MODEL` y `EMBEDDING_MODEL` en `.env`. En local se usan con Ollama: instálalo, descarga con `ollama pull` los modelos de `.env.example` y comprueba la conexión con `uv run python -m ariadna.llm` desde `api/`. Para usar un proveedor remoto basta con cambiar esas dos variables y poner su clave (el ejemplo de `.env.example` usa Gemini).

GitHub se conecta con una GitHub App propia: Redirect URI `http://localhost:8000/auth/callback`, Setup URL `http://localhost:8000/connections/github/setup`, permisos de lectura en Contents, de lectura y escritura en Issues (para que el agente cree issues a nombre de quien los aprueba) y de lectura en Members de organización (para instalarla en organizaciones) y eventos Push, Issues, Member, Membership, Organization, Repository y Team (los cinco últimos avisan de cambios de permisos). Sus datos van en `.env` y su clave privada en `github-app.pem`. Para recibir webhooks en local: `npx smee-client --url <canal de smee.io> --target http://localhost:8000/webhooks/github`, con el mismo secreto en la App y en `GITHUB_WEBHOOK_SECRET`.

Google Drive usa un cliente OAuth de tipo aplicación web en Google Cloud, con la API de Google Drive activada y Redirect URI `http://localhost:8000/connections/google/callback`. Su id y su secreto van en `GOOGLE_CLIENT_ID` y `GOOGLE_CLIENT_SECRET`; `CREDENTIALS_KEY` cifra los tokens guardados (el comando para generarla está en `.env.example`). Cada miembro conecta su propio Drive desde la web. Los avisos de cambios de Drive necesitan una URL pública HTTPS en `GOOGLE_WEBHOOK_URL`; en local, otro canal de smee.io: `npx smee-client --url <canal> --target http://localhost:8000/webhooks/google`.

Slack usa una app propia (api.slack.com/apps) con el permiso de usuario `chat:write` y Redirect URL `http://localhost:8000/connections/slack/callback`; su id y su secreto van en `SLACK_CLIENT_ID` y `SLACK_CLIENT_SECRET`. Cada miembro conecta su Slack desde la web y los mensajes que aprueba se publican a su nombre.

El servidor MCP (`docker compose` lo levanta como `mcp`) escucha en `MCP_URL`, por defecto `http://localhost:8001/mcp`. Cada miembro crea su token desde la web con «Conectar cliente MCP», que muestra el comando para añadirlo a Claude Code (`claude mcp add --transport http ariadna <MCP_URL> --header "Authorization: Bearer <token>"`); el cliente solo ve lo que ve esa persona en esa organización.

Las trazas y métricas van al contenedor `observability` (Grafana en http://localhost:3001, usuario y contraseña `admin`), que abre el tablero de Ariadna: latencia por etapa con el primer token, coste por modelo, errores por proveedor y las consultas recientes, cada una con su traza.

La empresa ficticia de demo, Teselia, vive en `demo/teselia`: repos de GitHub (`github/`, con sus equipos en `repos.toml`), issues (`issues/`) y documentos de Drive (`drive/`, con quién los ve en la cabecera). Para cargarla desde cero copia `demo/identities.example.toml` a `demo/identities.toml` con tu organización de GitHub, tus grupos de Google y las cuentas de cada persona, añade `http://localhost:8765/` como URI de redirección del cliente OAuth y ejecuta desde `api/` `uv run python -m ariadna.demo` (o solo `github`, `drive` o `ariadna`). Reescribe los repos de `repos.toml` (contenido e issues) y la carpeta «Teselia (demo)» de Drive, y da de alta a las personas en la organización de Ariadna. Después cada persona conecta GitHub y Drive desde la web.

`demo/questions.json` es el dataset de referencia para las evaluaciones: 93 preguntas de las dos personas de la demo, cada una con quién pregunta (`persona`), su tipo (`kind`), los documentos que la responden (`expected`, rutas dentro de `demo/teselia`) y una respuesta de referencia. Los tipos son `single`, `multi_hop` (combina varios documentos), `outdated` (hay un documento obsoleto que no debe usarse), `no_answer` (no está en el corpus) y `forbidden` (la respuesta está en documentos que esa persona no puede ver, listados en `hidden`). `test_demo` comprueba que cada persona puede leer sus documentos esperados y no los ocultos.

Evaluación de la búsqueda, desde `api/`: `uv run python -m ariadna.evals`. Indexa el corpus en una organización temporal (dentro de una transacción que se deshace al terminar) con el troceado, los embeddings y el filtro de permisos reales, hace cada pregunta como su persona e imprime Recall@1/3/5/10, MRR y nDCG@5 global, por persona y por tipo, más las fugas (documentos devueltos que esa persona no puede leer; si hay alguna, el comando falla). Guarda el resultado con su configuración en `evals/runs/`. Con `--rapido` usa 25 preguntas repartidas por tipo y con `--umbral 0.95` falla si Recall@5 baja de ese valor. El CI lo ejecuta en el job `evals`: el subconjunto rápido en cada PR y las 93 preguntas en `main`, con Ollama en el runner, la clave de Voyage como secreto `VOYAGE_API_KEY` y `.cache/` guardada entre ejecuciones con la caché de GitHub Actions. Los embeddings se guardan en `.cache/`, así que solo la primera ejecución con un modelo nuevo tarda. `context_recall` mide si los documentos esperados llegan a los fragmentos que el chat pasa al modelo. Los documentos de Drive con formato PDF se evalúan con su Markdown, no con el texto que extrae pypdf del PDF real.

Evaluación de las respuestas con un LLM como juez (`JUDGE_MODEL`), desde `api/`: `uv run python -m ariadna.judge muestra` genera 20 respuestas con el chat real en `evals/calibracion.json`, y `uv run python -m ariadna.judge calibra` mide cuánto coincide el juez con las notas de referencia de ese archivo. Los resultados y el método están en `docs/evals.md`. La batería adversarial (fugas entre usuarios y entre organizaciones, inyección y exfiltración) se lanza con `uv run python -m ariadna.attacks`; con `--fugas` solo las fugas, que no necesitan modelo y que el CI ejecuta en cada PR.

## Documentación

- [Diseño y decisiones](docs/arquitectura.md)
- [Plan y calendario](docs/plan.md)
- [Guía desde cero](docs/guia.md)