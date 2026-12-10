# Plan

Dedicación: 40 h por semana. Inicio: lunes 14 de diciembre de 2026. Entrega: viernes 19 de febrero de 2027.

Las tareas viven como issues en GitHub, con un milestone por fase. Este documento fija el orden, el calendario y cuándo se da por terminada cada fase. El diseño está en [arquitectura.md](arquitectura.md).

## Calendario

| Semana | Fechas | Fase |
|---|---|---|
| 1 | 14 a 18 dic | F0 Fundamentos |
| 2 | 21 a 25 dic (festivos) | F1 Multiorganización y conectores |
| 3 | 28 dic a 1 ene (festivos) | F1 |
| 4 | 4 a 8 ene | F1 |
| 5 | 11 a 15 ene | F2 Evals y búsqueda |
| 6 | 18 a 22 ene | F2 |
| 7 | 25 a 29 ene | F3 Permisos y seguridad |
| 8 | 1 a 5 feb | F4 Agente |
| 9 | 8 a 12 feb | F5 Producción y entrega |
| 10 | 15 a 19 feb | Colchón |

## F0 Fundamentos (14 a 18 dic)

Objetivo: entender las piezas con un RAG mínimo y dejar el esqueleto listo.

Conceptos: embeddings, troceado, similitud coseno, llamadas a herramientas, streaming.

- Monorepo con `api/` (FastAPI), `web/` (Next.js) y docker compose con PostgreSQL y pgvector.
- CI en GitHub Actions con lint y tests de api y web.
- LiteLLM con Ollama en local y un proveedor de pago por variable de entorno.
- RAG mínimo por consola sobre 20 archivos Markdown locales, con citas.

Terminada cuando: `docker compose up` levanta todo, el CI pasa y el RAG mínimo cita bien en 5 preguntas de prueba.

## F1 Multiorganización y conectores (21 dic a 8 ene)

Objetivo: datos reales entrando al índice con sus permisos.

- Modelo de datos y migraciones.
- Sesión de usuario y pertenencia a organizaciones.
- Cola de trabajos en PostgreSQL y worker.
- Conector de GitHub (GitHub App): repos, documentación e issues; permisos por colaborador y equipo; webhooks con firma verificada.
- Conector de Google Drive: OAuth, documentos y PDFs; permisos por usuario y grupo; notificaciones de cambios.
- Reconciliación periódica.
- Filtro de permisos básico en la búsqueda vectorial.
- Chat web con streaming y citas.

Terminada cuando: un cambio en un repo o documento aparece en el chat en menos de 2 minutos, y un usuario sin acceso a un documento nunca lo ve citado.

## F2 Evals y búsqueda (11 a 22 ene)

Objetivo: medir primero y mejorar después.

- Empresa ficticia de demo: 2 equipos, unos 200 documentos y permisos cruzados.
- Dataset de referencia de 60 a 100 preguntas, con preguntas de varios pasos y sin respuesta.
- Harness de evals: Recall@k, MRR, nDCG; fidelidad y corrección con LLM como juez calibrado a mano.
- Línea base con búsqueda vectorial simple.
- Troceado por estructura.
- Búsqueda híbrida (texto completo y vectores con RRF).
- Reranking.
- Evals en CI con umbrales y `docs/evals.md` con la tabla de experimentos.

Terminada cuando: cada mejora tiene su número frente a la línea base y el CI falla si Recall@5 baja del umbral.

## F3 Permisos y seguridad (25 a 29 ene)

Objetivo: que la seguridad esté demostrada con pruebas.

- Row Level Security en todas las tablas, con `organization_id` tomado de la sesión.
- Sincronización de permisos con revocación en menos de 2 minutos.
- Verificación de citas.
- Defensas contra inyección indirecta y exfiltración.
- Batería adversarial de al menos 50 ataques, bloqueante en CI.
- Rate limit y presupuesto de tokens por consulta.

Terminada cuando: la batería da 0 fugas y cada fila del modelo de amenazas tiene su prueba.

## F4 Agente (1 a 5 feb)

Objetivo: preguntas de varios pasos y acciones seguras.

- Bucle de herramientas con tope de pasos y de tiempo.
- Herramientas de lectura.
- Herramientas de escritura (issue de GitHub, mensaje de Slack) con aprobación, idempotencia y credenciales del usuario.
- Bandeja de aprobaciones en la web.
- Servidor MCP con la búsqueda con permisos.

Terminada cuando: las preguntas de varios pasos del dataset se resuelven en menos de 15 s y ninguna escritura ocurre sin aprobación.

## F5 Producción y entrega (8 a 12 feb)

Objetivo: una demo pública que se defiende sola.

- Trazas OpenTelemetry y panel de latencia, coste y errores.
- Caché de embeddings y reintentos con backoff ante rate limits.
- Despliegue de la demo con datos ficticios y usuarios de prueba con permisos distintos.
- README final con métricas reales, diagrama y GIF; vídeo demo de 3 minutos.
- Documento de diseño actualizado con lo aprendido.

Terminada cuando: la demo pública funciona y el README muestra las métricas de las evals.

## Colchón (15 a 19 feb)

Para lo que se haya retrasado. Si sobra tiempo: ensayar en voz alta las preguntas de entrevista de abajo.

## Rutina

- Lunes: elegir los issues de la semana dentro del milestone de la fase.
- Viernes: correr las evals completas, anotar el resultado en `docs/evals.md` y actualizar el estado del README.
- Un PR por issue, con `Closes: #N` en el pie del commit.

## Preguntas de entrevista que cubre

| Pregunta | Fases |
|---|---|
| Diseña RAG sobre documentos confidenciales con control de acceso por usuario | F1, F3 |
| Diseña un agente de búsqueda interna sin alucinaciones y con el índice en tiempo real | F1, F2, F4 |
| Defiende un RAG que ingiere documentos de terceros contra prompt injection | F3 |
| Diseña una plataforma RAG multiorganización | F1, F3 |
| ¿Cómo evalúas un sistema RAG antes y después de desplegarlo? | F2 |
| ¿Cómo controlas la latencia y el coste de un sistema con LLMs? | F5 |
