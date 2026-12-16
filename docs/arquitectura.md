# Ariadna: documento de diseño

Estado: borrador. Última revisión: 2026-12-10.

## 1. Contexto

Un equipo reparte su conocimiento entre repositorios, documentos y conversaciones. Buscar a mano es lento, y un asistente genérico no sabe qué puede ver cada persona: o responde con todo (y filtra lo que no debe) o no responde con nada útil.

## 2. Objetivos

- Responder en lenguaje natural con citas a los documentos de origen.
- Respetar siempre los permisos que cada persona tiene en el sistema de origen.
- Ejecutar acciones de escritura solo con aprobación explícita del usuario.
- Medir calidad y seguridad de forma automática en cada cambio.

## 3. Fuera de alcance

- Fine-tuning de modelos.
- Conectores distintos de GitHub, Google Drive y Slack.
- SSO empresarial (SAML, SCIM), facturación y planes.
- App móvil.

## 4. Requisitos no funcionales

Valores iniciales; se revisan con la línea base de la fase 2.

| Métrica | Objetivo |
|---|---|
| Primer token de una pregunta simple | p95 < 1,5 s |
| Respuesta completa de una pregunta simple | p95 < 4 s |
| Pregunta de varios pasos del agente | < 15 s y como máximo 6 pasos |
| Frescura del índice tras un cambio en el origen | < 2 min por webhook, < 1 h por reconciliación |
| Propagación de un permiso revocado | < 2 min |
| Coste por consulta | < 0,01 US$ |
| Recall@5 en el dataset de referencia | ≥ 0,85 |
| Fugas en la batería adversarial | 0 |

## 5. Arquitectura

```mermaid
flowchart LR
  GH[GitHub]
  GD[Google Drive]
  SL[Slack]
  LLM[Proveedores LLM vía LiteLLM]
  OBS[Trazas OpenTelemetry]

  subgraph Ariadna
    WEB[web: Next.js]
    API[api: FastAPI]
    WK[worker de ingesta]
    MCP[servidor MCP]
    DB[(PostgreSQL: pgvector, texto completo, RLS, cola)]
  end

  GH -- webhooks --> API
  GD -- notificaciones de cambios --> API
  API -- encola trabajos --> DB
  WK -- toma trabajos --> DB
  WK -- contenido y permisos --> GH
  WK -- contenido y permisos --> GD
  WK -- embeddings --> LLM
  WEB --> API
  MCP -- búsqueda con filtro de permisos --> DB
  API -- búsqueda con filtro de permisos --> DB
  API -- generación y herramientas --> LLM
  API -- acciones aprobadas --> GH
  API -- acciones aprobadas --> SL
  API -.-> OBS
  WK -.-> OBS
```

| Componente | Responsabilidad |
|---|---|
| web | Chat con streaming y citas, bandeja de aprobaciones, gestión de conexiones |
| api | Sesión, webhooks, consulta (búsqueda y generación), agente, aprobaciones, auditoría |
| worker | Cola de ingesta: descarga, parseo, troceado, embeddings y permisos |
| mcp | Expone la búsqueda con permisos a otros agentes, con la identidad del usuario |
| PostgreSQL | Datos, vectores, texto completo, cola de trabajos y aislamiento por organización |

api y worker son el mismo paquete de Python con dos puntos de entrada.

## 6. Modelo de datos

Todas las tablas llevan `organization_id` y una política de Row Level Security, salvo `organizations` y `users`: una persona puede pertenecer a varias organizaciones a través de `memberships`. Las claves foráneas incluyen `organization_id`, así que la base impide enlazar filas de organizaciones distintas. El esquema vive en `db/migrations`.

Cómo se aplica RLS: las peticiones de un usuario (`/search` y `/chat`) cambian, solo dentro de su transacción, al rol `ariadna_app`, que no puede saltarse RLS, y fijan `app.organization_id` con la organización de la sesión (`SET LOCAL ROLE` y `set_config(..., true)`, que se deshacen al terminar la transacción, así que no pasan de una petición a otra por el pool). Cada política compara el `organization_id` de la fila con `current_organization_id()`, para leer y para escribir; sin organización fijada no se ve ninguna fila. El inicio de sesión, las conexiones, los webhooks y el worker usan el rol propietario, que se salta RLS, porque trabajan entre organizaciones (por ejemplo, averiguar qué organización tiene una instalación de GitHub). Las evals buscan también dentro de ese ámbito, así que cada ejecución comprueba a la vez el filtro de permisos y RLS. El rol solo tiene los permisos que usan esas rutas (lectura de lo que consulta la búsqueda, alta de conexiones, cuentas de Drive, trabajos y auditoría, y cambiar el `google_email` del propio usuario); no hay permisos por defecto, así que cada tabla nueva necesita en su migración sus `GRANT` y su política.

Triggers: `set_updated_at` mantiene `updated_at` en `connections`, `documents`, `jobs`, `agent_actions` y `drive_accounts`. `jobs_notify_queued` envía `NOTIFY jobs` cuando un trabajo queda en cola, para despertar a los workers sin sondeo.

GitHub: los permisos de un repo privado son sus colaboradores efectivos (`affiliation=all`), que ya incluyen a quien accede por equipo o por la organización; por eso los equipos no se guardan como principals. Un repo público usa el principal `public`.

Google Drive: cada miembro conecta su propia cuenta de Google (OAuth con `drive.readonly`; el token de refresco se guarda cifrado con `CREDENTIALS_KEY`). Con ese token el worker lista los Google Docs y PDF que esa persona puede abrir, y Google ya resuelve ahí la compartición directa, por grupo, por dominio y por unidad compartida. Cada archivo listado da acceso al principal `user` con el email de esa cuenta. Así, un documento compartido con un grupo lo ven solo los miembros que conectaron Drive; quien sale del grupo lo deja de ver en la siguiente sincronización, y un documento sin lectores se borra del índice. No se listan los grupos de Google porque una cuenta personal no puede leer sus miembros.

Los cambios de Drive llegan por notificaciones push: cada cuenta abre un canal de `changes.watch` que dura 6 días, y la sincronización horaria lo renueva cuando le queda menos de uno. Google devuelve en cada aviso el token secreto del canal, que se compara con su hash guardado. Un aviso válido encola una sincronización completa de esa cuenta, salvo que ya haya una esperando. Google Docs agrupa las ediciones y las anuncia alrededor de un minuto después. Techo: cada aviso vuelve a listar todo el Drive de la cuenta y solo descarga lo modificado; con Drives de miles de archivos convendrá pasar a `changes.list` con su token de página.

No soportado en Drive:

- Quien no conecta su Drive no ve documentos de Drive, aunque Google le dé acceso.
- Archivos compartidos solo por enlace que la persona nunca abrió: no aparecen en su listado.
- Hojas de cálculo, presentaciones, Word, imágenes y demás formatos.
- PDF escaneados sin capa de texto (no hay OCR): no generan fragmentos y no aparecen en las búsquedas.

| Tabla | Contenido |
|---|---|
| organizations | Empresa (tenant) |
| users | Persona y sus identidades externas (login de GitHub, cuenta de Google) |
| memberships | Usuario dentro de una organización y su rol |
| principals | A quién da permisos el origen: usuario, grupo, equipo de GitHub, dominio, enlace público |
| principal_members | Miembros de cada grupo o equipo, por su identidad en el origen; se cruzan con `users` al consultar |
| connections | Credenciales cifradas y estado de sincronización por origen |
| drive_accounts | Cuenta de Google de cada miembro en la conexión de Drive y su token de refresco cifrado |
| documents | Id externo, título, URL, hash del contenido, fecha de modificación en el origen |
| document_access | Qué principals pueden ver cada documento |
| chunks | Texto, embedding, `tsvector`, posición y metadatos |
| jobs | Cola de ingesta (`FOR UPDATE SKIP LOCKED`) |
| agent_actions | Acción propuesta, estado (pendiente, aprobada, rechazada, ejecutada) y clave de idempotencia |
| audit_log | Quién preguntó qué, qué se recuperó y qué se ejecutó |

## 7. Flujos

### Ingesta

1. Llega un webhook => se verifica la firma => se encola un trabajo (idempotente por id de evento).
2. El worker descarga el contenido y los permisos actuales del documento.
3. Si el hash no cambió, solo se actualiza `document_access`.
4. Troceado por estructura: encabezados en Markdown, funciones en código, tablas enteras.
5. Embeddings en lote y reemplazo de los fragmentos del documento en una sola transacción.
6. Reconciliación periódica: compara el listado del origen con el índice para recuperar webhooks perdidos y borrar lo eliminado.

### Consulta

1. Se resuelven los principals del usuario (él mismo, sus grupos y sus equipos).
2. Búsqueda vectorial con el filtro de `document_access` dentro de la misma consulta SQL, reordenada después con un reranker; RLS limita a la organización de la sesión.
3. Fusión de rankings (RRF) => reranking => top-k.
4. Prompt con el contenido recuperado delimitado como datos no confiables.
5. Respuesta en streaming con citas; se comprueba que cada cita apunta a un fragmento recuperado.
6. Traza y registro de auditoría.

### Acción del agente

1. El agente propone una escritura => se guarda en `agent_actions` como pendiente, con clave de idempotencia.
2. El usuario la aprueba o la rechaza en la web.
3. Se ejecuta con las credenciales y permisos del usuario, nunca con los de un administrador.
4. Se registra el resultado en la auditoría.

La clave de idempotencia es un hash del usuario, la herramienta y los argumentos: si el agente propone dos veces lo mismo, recibe la acción que ya existe. Aprobar es una transición atómica de `pending` a `approved` que se confirma antes de llamar a la herramienta, así que una segunda aprobación (otra pestaña, un doble clic) encuentra la acción ya aprobada y responde 409. Si el proceso cae entre la aprobación y el resultado, la acción se queda en `approved` y no se reintenta: es preferible una acción sin hacer, visible en la bandeja, que un issue o un mensaje duplicado.

## 8. Agente

- Bucle de llamadas a herramientas con un tope de 6 pasos y 15 s.
- Lectura: `search_documents`, `read_document`.
- Escritura, siempre con aprobación: `create_github_issue`, `post_slack_message`.
- Las instrucciones que aparezcan dentro de un documento se tratan como texto citado, nunca como órdenes.

### Servidor MCP

Otros agentes (Claude Code, Claude Desktop) usan `search_documents` y `read_document` por MCP con Streamable HTTP, en un proceso aparte (`ariadna.mcp_server`, `MCP_URL`). Cada miembro crea desde la web un token para una organización: se guarda solo su hash, caduca a los 90 días y deja de valer si el usuario sale de la organización. El servidor convierte el token en la misma identidad que una sesión, así que cada llamada pasa por RLS y por el filtro de permisos en SQL; `read_document` aplica ese mismo filtro, porque un cliente MCP puede pedir cualquier id y no solo los que ya encontró. Las búsquedas cuentan para el límite de consultas y búsquedas y lecturas quedan en la auditoría (`mcp_search`, `mcp_read`).

Los tokens son estáticos para que el cliente los pase en la cabecera `Authorization`. Si la demo necesitara clientes que solo admiten OAuth, el siguiente paso es un servidor de autorización OAuth 2.1 delante, con el login de GitHub que ya existe.

## 9. Modelo de amenazas

| Amenaza | Mitigación | Prueba |
|---|---|---|
| Un usuario recupera documentos que no puede ver | Filtro de permisos en la consulta SQL y verificación de citas | Batería de fugas entre usuarios |
| Una organización ve datos de otra | RLS en todas las tablas; `organization_id` sale de la sesión, nunca del cliente | Batería de fugas entre organizaciones |
| Un permiso revocado sigue visible | Eventos de permisos, reconciliación y caducidad | Revocar => preguntar => ausente en < 2 min: en GitHub, sacar a una persona de su equipo la oculta en 9 s; en Drive, dejar de compartir con su grupo la oculta en un minuto como máximo |
| Inyección indirecta dentro de un documento | Contenido delimitado como datos, escrituras con aprobación, filtrado de la salida | Documentos trampa en la batería adversarial |
| Un cliente MCP lee lo que su usuario no puede ver | Token por usuario y organización; la misma consulta con filtro de permisos y RLS que el chat, también al leer un documento por id | Prueba de punta a punta con dos personas de la demo: el miembro no encuentra ni puede leer un documento del owner; prueba de tokens contra Postgres en el CI |
| Exfiltración por enlaces o imágenes en la respuesta | Solo se muestran URLs de fuentes citadas | Prueba de exfiltración |
| Webhooks falsificados | Verificación de firma HMAC | Petición con firma inválida |
| Robo de credenciales de conexión | Tokens cifrados en reposo y alcances OAuth mínimos | Revisión |
| Abuso y coste desbocado | Rate limit por usuario y presupuesto de tokens por consulta | `test_too_many_queries_in_a_minute_get_a_429`, `test_context_is_cut_by_relevance_to_fit_the_token_budget` y `test_the_answer_is_capped_in_tokens` |

Revocación: en GitHub, los eventos `member`, `membership`, `team`, `organization` y `repository` encolan una resincronización solo de accesos (colaboradores efectivos de cada repo, sin volver a descargar contenido); en Drive, el canal de cambios avisa de las ediciones pero no de que a alguien le quiten el acceso a un archivo compartido con un grupo (comprobado: la API deja de listarlo y no llega ningún aviso), así que el worker lista los archivos de cada cuenta una vez por minuto (`drive_sync_access`, sin descargar contenido) y actualiza sus accesos; si aparece un archivo nuevo o modificado, encola la sincronización completa. Si se pierde un aviso, el acceso caduca solo: cada fila de `document_access` guarda cuándo la confirmó una sincronización y la búsqueda ignora las que llevan más de 2 horas sin confirmar; la reconciliación horaria las renueva mientras sigan vigentes en el origen.

Límites de uso: cada usuario puede hacer 10 consultas por minuto en cada organización entre `/chat` y `/search`; se cuentan en `audit_log`, que registra ambas, así que el límite vale aunque haya varias instancias de la API, y al pasarlo la API responde 429 (`rate_limited`). Cada consulta tiene además un presupuesto de tokens: el prompt se arma con los fragmentos en orden de relevancia mientras quepa en 3.000 tokens (contados con el tokenizador del modelo vía LiteLLM) y la respuesta tiene un tope de 800.

## 10. Evaluación

- **Dataset de referencia:** 60 a 100 preguntas sobre una empresa ficticia, con documentos esperados y respuesta de referencia. Incluye preguntas de varios pasos y preguntas sin respuesta (el sistema debe decir que no lo sabe).
- **Búsqueda:** Recall@k, MRR, nDCG.
- **Respuesta:** fidelidad a la fuente y corrección con LLM como juez, calibrado contra 20 respuestas puntuadas a mano; tasa de citas válidas; tasa de abstención correcta.
- **Batería adversarial:** fugas entre usuarios y entre organizaciones, inyección indirecta y exfiltración.
- **CI:** cada PR corre el subconjunto rápido y `main` corre el completo. Una fuga, o Recall@5 bajo el umbral, bloquea el merge.
- **Registro de experimentos:** cada cambio de troceado, embeddings, búsqueda, prompt o modelo deja su resultado en `docs/evals.md` (se crea en la fase 2).

## 11. Observabilidad

- Una traza OpenTelemetry por consulta (`telemetry.py`): la petición HTTP y, dentro, el embedding de la pregunta (`search.embed`), la búsqueda en la base (`search.vector`), el reranking (`search.rerank`) y cada paso del modelo (`agent.step`). El servidor MCP traza cada herramienta (`mcp.*`) y el worker cada trabajo (`job.*`). El `trace_id` queda en la auditoría de cada consulta.
- Métricas: un histograma por etapa (incluido `first_token`, el tiempo hasta el primer texto de la respuesta), el coste de cada llamada que calcula LiteLLM y los fallos de cada proveedor. Las series de coste y de errores de los modelos configurados se crean a cero al arrancar, porque Prometheus no cuenta el primer incremento de una serie nueva.
- Todo sale por OTLP a `OTEL_EXPORTER_OTLP_ENDPOINT`; sin esa variable no se exporta nada (tests y CI). En local va a `grafana/otel-lgtm`, un contenedor con Tempo, Prometheus y Grafana, con el tablero `observability/ariadna.json` ya cargado: p95 del primer token, consultas, coste y errores de las últimas 24 h, p50 y p95 por etapa, coste por modelo, errores por proveedor y las consultas recientes, cada una enlazada a su traza.

## 12. Decisiones

| Decisión | Alternativas | Motivo |
|---|---|---|
| PostgreSQL para vectores, texto completo y cola | Base vectorial dedicada y Redis | Un solo servicio; filtro de permisos y búsqueda en la misma consulta; RLS nativo. Techo: decenas de millones de fragmentos |
| Filtro de permisos dentro de la consulta | Filtrar después de recuperar | Filtrar después devuelve menos de k resultados y llega tarde; dentro de la consulta es correcto por construcción |
| LiteLLM | SDK de cada proveedor, LangChain | Una interfaz con llamadas a herramientas para Anthropic, OpenAI y Ollama, con coste por llamada y sin un framework encima |
| Bucle de agente propio | LangGraph y otros frameworks | Son pocas decenas de líneas; control total de límites, aprobaciones y trazas |
| Cola en PostgreSQL | Celery y Redis | Volumen bajo y un servicio menos. Techo: miles de trabajos por minuto |
| Servidor MCP en un proceso aparte con tokens propios | Montarlo dentro de la api; OAuth 2.1 completo | Se despliega y escala por separado sin tocar el ciclo de vida de la api; los tokens con cabecera bastan para los clientes de escritorio y de terminal |
| Monorepo | Repos separados | Un solo CI para un proyecto de una persona |
| Python y FastAPI | Node | Ecosistema de IA y demanda de las ofertas |

## 13. Riesgos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Permisos de Google Drive complejos (herencia de carpetas, dominios, enlaces) | Alto | Empezar por GitHub; en Drive, primero usuario y grupo, y documentar lo no soportado |
| Primer proyecto con LLMs | Medio | Fase 0 dedicada a fundamentos con un RAG mínimo |
| Coste de APIs durante el desarrollo | Medio | Ollama en local para iterar, proveedor de pago para evals y límite de gasto en cada cuenta |
| Webhooks en desarrollo local | Bajo | Túnel (smee.io o cloudflared) |
| Datos de demo poco realistas | Medio | Empresa ficticia con 2 equipos, unos 200 documentos, permisos cruzados y documentos trampa |

## 14. Preguntas abiertas

- ¿Verificar en el origen los permisos de los documentos citados antes de responder? Más seguro, pero más lento.
- ¿Embeddings locales o de proveedor? Se decide con evals en la fase 2.
- ¿Dónde se despliega la demo?
