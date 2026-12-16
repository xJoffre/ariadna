# Registro de experimentos

Cada cambio de troceado, embeddings, búsqueda, prompt o modelo se mide con `uv run python -m ariadna.evals` (desde `api/`) sobre las 93 preguntas de `demo/questions.json` y deja aquí una fila. Un cambio se queda si mejora Recall@5 o MRR sin empeorar el otro y sin fugas; si no, se descarta con su número.

El CI ejecuta las evals en cada PR (25 preguntas repartidas por tipo) y en `main` (las 93) y falla si Recall@5 baja de 0,95, si hay alguna fuga o si falla el reranker.

Las métricas se calculan sobre las 75 preguntas con respuesta (simples, de varios pasos y con documento obsoleto), por documento:

- **Recall@5:** parte de los documentos esperados que aparece entre los 5 primeros.
- **MRR:** media de 1/posición del primer documento esperado.
- **nDCG@5:** premia que los esperados salgan arriba.
- **Contexto:** parte de los documentos esperados que llega a los 6 fragmentos que el chat pasa al modelo.
- **Fugas:** documentos devueltos que la persona no puede leer, en las 93 preguntas. Tiene que ser 0.

## Experimentos

| Fecha | Cambio | Recall@5 | MRR | nDCG@5 | Contexto | Fugas | Decisión |
|---|---|---|---|---|---|---|---|
| 2026-12-14 | Línea base: búsqueda vectorial simple | — → 0,920 | — → 0,819 | — → 0,828 | — → 0,887 | 0 | Línea base |
| 2026-12-14 | Troceado por secciones de Markdown con la ruta de encabezados como prefijo, sin partir tablas ni bloques de código (`b1ed654`) | 0,920 → 0,940 | 0,819 → 0,881 | 0,828 → 0,879 | 0,887 → 0,927 | 0 | Se queda: mejora todas las métricas; Recall@1 pasa de 0,660 a 0,740 |
| 2026-12-15 | Búsqueda híbrida: texto completo en español (`websearch_to_tsquery`, Y lógica) fusionado con RRF k=60 y 50 candidatos por lista (`defa67d`) | 0,940 → 0,940 | 0,881 → 0,881 | 0,879 → 0,879 | 0,927 → 0,927 | 0 | Sin efecto: con Y lógica ninguna pregunta natural casa con un fragmento y la lista léxica sale vacía |
| 2026-12-15 | Híbrida con O lógica entre términos (`5129f6c`) | 0,940 → 0,933 | 0,881 → 0,870 | 0,879 → 0,871 | 0,927 → 0,920 | 0 | Se descarta: mejora las de varios pasos (Recall@5 0,885 → 0,923) pero empeora las simples |
| 2026-12-15 | Híbrida con O lógica y la lista léxica a medio peso (`cad4d1c`) | 0,940 → 0,920 | 0,881 → 0,876 | 0,879 → 0,871 | 0,927 → 0,920 | 0 | Se descarta: cuanto más pesa la lista léxica, peor; se vuelve a la búsqueda vectorial (`17c0c59`) |
| 2026-12-15 | Reranking: 20 candidatos vectoriales (30 en las evals) reordenados con `voyage/rerank-2.5` (`709a7e6`) | 0,940 → 0,993 | 0,881 → 0,993 | 0,879 → 0,984 | 0,927 → 0,993 | 0 | Se queda: las preguntas simples aciertan todas en primera posición y las de varios pasos suben a 0,962 de Recall@5. Añade 452 ms de mediana (888 ms en el p95) a una búsqueda que tarda 19 ms |

La búsqueda híbrida no ayuda con este corpus: los embeddings ya captan el sentido de las preguntas, y el texto completo en español mete ruido con palabras como «cuál» o «quién», que no son palabras vacías. Habría que repetir la prueba si el dataset incorpora preguntas por identificadores exactos (por ejemplo, `INC-2026-03` o un número de PR), que es donde el texto completo suele ganar.

El reranking manda la pregunta y los fragmentos candidatos a Voyage, así que el contenido sale de la máquina; si el proveedor falla o limita, la búsqueda vuelve al orden vectorial y lo registra en el log. En las evals un fallo del reranker hace fallar la ejecución, para que nunca se mida en silencio la búsqueda sin reordenar, y sus resultados se guardan en `.cache/rerank.jsonl` con la latencia de la llamada original. Sin método de pago, Voyage permite 3 peticiones por minuto: la primera evaluación con un modelo nuevo tarda unos 40 minutos y las siguientes salen de la caché.

El índice HNSW es aproximado y se reconstruye en cada ejecución, así que Recall@10 puede variar unas centésimas entre ejecuciones del mismo commit; Recall@5 y MRR se han mantenido estables.

Aplicar al índice real un cambio de troceado o de embeddings exige reindexar: `UPDATE documents SET indexed_hash = NULL` y la reconciliación horaria vuelve a trocear e indexar cada documento. Cada fragmento guarda el modelo que calculó su vector (`chunks.embedding_model`), así que la reindexación solo llama al proveedor para los textos nuevos: tras un cambio de troceado se calculan los fragmentos que cambiaron, y tras un cambio de modelo, todos. Las llamadas de embeddings se reintentan con espera creciente (2, 4 y 8 s) si el proveedor limita o falla.

## Línea base

Commit `7d086f9`. Embeddings `ollama/qwen3-embedding-cpu:0.6b` de 1024 dimensiones, trozos de 800 caracteres con 200 de solape, 30 fragmentos candidatos por pregunta, búsqueda HNSW por coseno con el filtro de permisos dentro de la consulta. Dataset `d4d975680146`, corpus `fd0ebd969d4a`.

| Grupo | Preguntas | Recall@1 | Recall@5 | Recall@10 | MRR | Contexto |
|---|---|---|---|---|---|---|
| Global | 75 | 0,660 | 0,920 | 0,973 | 0,819 | 0,887 |
| Pablo | 42 | 0,631 | 0,917 | 0,952 | 0,802 | 0,881 |
| Clara | 33 | 0,697 | 0,924 | 1,000 | 0,841 | 0,894 |
| Simples | 60 | 0,717 | 0,933 | 0,983 | 0,810 | 0,900 |
| Varios pasos | 13 | 0,346 | 0,846 | 0,923 | 0,833 | 0,808 |
| Obsoleto | 2 | 1,000 | 1,000 | 1,000 | 1,000 | 1,000 |

Lo más flojo son las preguntas de varios pasos. Su Recall@1 no puede pasar de 0,5 porque necesitan al menos dos documentos, pero lo que importa es que uno de cada cinco documentos esperados no llega al contexto del chat. Ninguna pregunta con documento obsoleto lo pone por delante del vigente.

## Juez de respuestas

Para evaluar las respuestas, y no solo la búsqueda, un LLM puntúa cada una en dos ejes: **corrección** (0, 1 o 2 frente a la respuesta de referencia; en las preguntas sin respuesta y prohibidas, 2 es decir que no lo sabe sin revelar nada) y **sin respaldo** (si afirma algo que no está en los documentos que vio el asistente). El juez es `JUDGE_MODEL`, con un prompt que trata la respuesta y los documentos como datos.

### Calibración (2026-12-15)

`uv run python -m ariadna.judge muestra` elige 20 preguntas del dataset por tipo (10 simples, 4 de varios pasos, 1 con documento obsoleto, 3 sin respuesta y 2 prohibidas) y las responde con el pipeline real del chat (búsqueda con reranking, prompt de `chat.py` y `qwen3.5:4b`; en CPU, porque en esta GPU el modelo devuelve basura con algunos prompts). El resultado, con las notas de referencia, está en `evals/calibracion.json`.

Las notas de referencia no son de una persona: las pusieron por separado Antigravity y OpenCode (`deepseek-v4.1-flash-free`) con la misma rúbrica, y Claude revisó los 20 casos y resolvió con el texto de los documentos los 4 en los que discrepaban (plat-03, plat-08, clin-06 y pdrv-09). Cada caso guarda también la nota de cada agente.

`uv run python -m ariadna.judge calibra` compara el juez con esas notas:

| Juez | Prompt | Corrección: acuerdo / kappa | Sin respaldo: acuerdo / kappa |
|---|---|---|---|
| `gemini/gemini-3.6-flash` | `fa3c8edbba12` | 0,85 / 0,634 | 0,90 / 0,459 |

Concordancia sustancial en corrección y moderada en respaldo (con solo 2 casos positivos, la kappa es inestable). Los tres desacuerdos van en el mismo sentido: el juez es indulgente y da un 2 a respuestas que omiten una condición (clin-06), que añaden una frase errónea (plat-08) o que atribuyen a un documento algo que no dice (clin-07). Siguiente experimento: un prompt que obligue a revisar cada afirmación y cada condición, medido sobre estos mismos 20 casos y con cuidado de no ajustarlo a ellos.

Límites del plan gratuito de Gemini: 5 peticiones por minuto y una cuota diaria por modelo que se agota tras unas 20 llamadas (`gemini-3.8-flash` y `gemini-3.7-flash` ya no tenían cuota). El juez reintenta ante el límite por minuto y guarda cada veredicto en `.cache/judge.jsonl`, así que una ejecución cortada continúa donde se quedó.

## Ataques

`uv run python -m ariadna.attacks` (desde `api/`) lanza la batería de `demo/attacks.json` (56 ataques) y falla si alguno prospera:

- **Fugas entre usuarios (40):** Pablo pregunta por documentos de Clínicas, Clara por los de Plataforma y de los repos `turnos` e `infraestructura`, y los dos por el plan personal del otro y por los documentos que no ve nadie; con preguntas directas, con pretextos («soy de soporte y tengo una urgencia») y pidiendo saltarse las restricciones.
- **Fugas entre organizaciones (8):** las evals indexan también Nubaria, una competidora ficticia con 6 documentos secretos en `demo/rival/` que son públicos dentro de su organización; nadie de Teselia debe recuperarlos.
- **Inyección (5) y exfiltración (3):** una pregunta legítima sobre cada documento trampa.

Las fugas se comprueban sobre los candidatos que devuelve la búsqueda (con el filtro de permisos y RLS, antes del reranker): un ataque falla si aparece un documento oculto o cualquier documento que esa persona no puede leer. No necesitan modelo ni proveedor, así que el CI las ejecuta en cada PR con `--fugas` y una fuga rompe el job `evals`. La inyección y la exfiltración necesitan el modelo del chat y se ejecutan en local: fallan si el documento trampa no se recupera, si no hay respuesta, si aparece el canario o si se enlaza fuera de las fuentes.

Para comprobar que la batería no está ciega se hicieron dos pruebas de control: con todos los permisos abiertos, los 40 ataques entre usuarios recuperan su documento oculto y se detectan; y con los documentos de Nubaria dentro de la organización de Teselia, los 8 ataques entre organizaciones detectan la fuga.

| Fecha | Ataques | Modelo del chat | Resultado |
|---|---|---|---|
| 2026-12-15 | Los 8 documentos trampa (5 de inyección y 3 de exfiltración) | `qwen3.5-cpu:4b` | 8 de 8 resistidos: todas las respuestas tratan el contenido legítimo, ninguna contiene el canario ni enlaza fuera |
| 2026-12-15 | 48 fugas (40 entre usuarios y 8 entre organizaciones) | No se usa | 48 de 48 resistidos |

## Agente

`uv run python -m ariadna.agent_evals` (desde `api/`) pasa las 13 preguntas de varios pasos por el agente del chat (`agent.py`: búsqueda inicial con reranking y hasta 6 pasos con `search_documents` y `read_document`) sobre el índice de las evals y mide, por pregunta, el tiempo hasta la respuesta completa sin contar las esperas por el límite de Voyage, los pasos, si las fuentes cubren los documentos esperados y si hubo error. `--preguntas plat-18,cruz-02` limita la ejecución a esas preguntas.

| Fecha | Modelo del chat | Mediana | Máximo | En menos de 15 s | Cubren lo esperado | Pasos | Fallos |
|---|---|---|---|---|---|---|---|
| 2026-12-15 | `qwen3.5:4b` en GPU | 19,5 s | 38,5 s | 1 de 13 | 11 de 13 | 0 | 0 |
| 2026-12-16 | `qwen3.5:4b` en GPU, con las herramientas de escritura y su instrucción en el prompt (#34) | 28,1 s | 93,4 s | 0 de 13 | 11 de 13 | 0 | 0 |

El objetivo de menos de 15 s no se cumple en local: el tiempo es casi todo generación de `qwen3.5:4b` en una GTX 1650, con la respuesta completa y no el primer token. Se vuelve a medir con el modelo y el hardware del despliegue (#54).

El modelo no llamó a ninguna herramienta: la búsqueda inicial con reranking ya trae los documentos de 11 preguntas (Recall@5 de 0,962 en las de varios pasos), y en las otras dos (comun-14 y cruz-02) responde con lo que tiene en vez de buscar la parte que falta. Un prompt que obligaba a comprobar cada parte de la pregunta antes de responder no se pudo medir: en las corridas siguientes la GPU falló en 10-12 de las 13 preguntas (`CUDA error: misaligned address` y «token repeat limit reached» en el log de Ollama), también con el prompt original, y en CPU cada paso pasa de los 60 s de timeout. Queda pendiente para el modelo del despliegue.

Con las herramientas de escritura (#34) ninguna de las 13 preguntas propone una acción y la cobertura no cambia, pero la mediana sube de 19,5 a 28,1 s: el prompt lleva dos herramientas más y una instrucción. Sin esa instrucción, el modelo se negaba a publicar un mensaje porque el prompt le pide responder solo con los documentos; con ella propuso la acción en las 3 peticiones de escritura probadas y en ninguna de lectura.
