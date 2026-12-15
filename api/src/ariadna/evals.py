import argparse
import hashlib
import json
import math
import random
import statistics
import subprocess
import sys
import time
from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, NamedTuple

import psycopg
from psycopg import Connection

from ariadna import index_db, indexing, llm, search
from ariadna.accounts import Context
from ariadna.accounts_db import add_member, ensure_github_user, link_google_email
from ariadna.chat import TOP_K as CONTEXT_CHUNKS
from ariadna.config import (
    DATABASE_URL,
    DEMO_DIR,
    EMBEDDING_MODEL,
    RERANK_MODEL,
    ROOT,
)
from ariadna.db import organization_scope
from ariadna.demo import (
    CORPUS,
    RIVAL,
    can_read,
    people,
    read_markdown,
    repositories,
)
from ariadna.github_connector import markdown_title
from ariadna.index_db import Document, Grantee
from ariadna.indexing import Embedder
from ariadna.retrieval import CHUNK_OVERLAP, CHUNK_SIZE, CHUNKING_STRATEGY
from ariadna.search import Reranker

QUESTIONS = DEMO_DIR / "questions.json"
RUNS = ROOT / "evals" / "runs"
QUICK_SEED = 24
QUICK_QUOTAS = {
    "single": 12,
    "multi_hop": 6,
    "outdated": 2,
    "no_answer": 2,
    "forbidden": 3,
}
EMBEDDING_CACHE = ROOT / ".cache" / "embeddings.jsonl"
RERANK_CACHE = ROOT / ".cache" / "rerank.jsonl"
RETRY_ATTEMPTS = 8
RETRY_SECONDS = 30
ANSWERED = {"single", "multi_hop", "outdated"}
CUTOFFS = (1, 3, 5, 10)
NDCG_CUTOFF = 5
CANDIDATE_CHUNKS = 30
CORPUS_DATE = datetime(2026, 12, 1, tzinfo=UTC)
FIRST_GITHUB_USER_ID = -900_000
METRICS = [
    *(f"recall@{k}" for k in CUTOFFS),
    "mrr",
    f"ndcg@{NDCG_CUTOFF}",
    "context_recall",
]


class Persona(NamedTuple):
    key: str
    github_user_id: int
    google_email: str
    context: Context


def stratified(
    cases: list[dict[str, Any]], quotas: dict[str, int], seed: int
) -> list[dict[str, Any]]:
    chooser = random.Random(seed)
    return [
        case
        for kind, quota in quotas.items()
        for case in chooser.sample(
            [case for case in cases if case["kind"] == kind], quota
        )
    ]


def recall(ranked: list[str], expected: set[str], k: int) -> float:
    return len(set(ranked[:k]) & expected) / len(expected)


def reciprocal_rank(ranked: list[str], expected: set[str]) -> float:
    return next(
        (1 / position for position, path in enumerate(ranked, 1) if path in expected),
        0.0,
    )


def ndcg(ranked: list[str], expected: set[str], k: int) -> float:
    gain = sum(
        1 / math.log2(position + 1)
        for position, path in enumerate(ranked[:k], 1)
        if path in expected
    )
    ideal = sum(
        1 / math.log2(position + 1) for position in range(1, min(len(expected), k) + 1)
    )
    return gain / ideal


def outdated_first(ranked: list[str], expected: set[str], outdated: set[str]) -> bool:
    return next(
        (path in outdated for path in ranked if path in expected | outdated), False
    )


def scores(chunks: list[str], expected: set[str]) -> dict[str, float]:
    ranked = list(dict.fromkeys(chunks))
    return {
        **{f"recall@{k}": recall(ranked, expected, k) for k in CUTOFFS},
        "mrr": reciprocal_rank(ranked, expected),
        f"ndcg@{NDCG_CUTOFF}": ndcg(ranked, expected, NDCG_CUTOFF),
        "context_recall": recall(chunks, expected, CONTEXT_CHUNKS),
    }


def mean(results: list[dict[str, Any]]) -> dict[str, float]:
    return {
        "n": len(results),
        **{
            metric: round(sum(result[metric] for result in results) / len(results), 3)
            for metric in METRICS
        },
    }


def cache_key(*parts: str) -> str:
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()


def load_cache(path: Path) -> dict[str, Any]:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch()
    text = path.read_text(encoding="utf-8")
    if text and not text.endswith("\n"):
        with path.open("a", encoding="utf-8") as cache:
            cache.write("\n")
    entries = {}
    for line in text.splitlines():
        try:
            key, value = json.loads(line)
        except ValueError:
            continue
        entries[key] = value
    return entries


def store(path: Path, entries: dict[str, Any], key: str, value: Any) -> None:
    entries[key] = value
    with path.open("a", encoding="utf-8") as cache:
        cache.write(json.dumps([key, value]) + "\n")


def cached(embed: Embedder) -> Embedder:
    vectors = load_cache(EMBEDDING_CACHE)

    def lookup(texts: list[str], dimensions: int) -> list[list[float]]:
        keys = [cache_key(EMBEDDING_MODEL, str(dimensions), text) for text in texts]
        missing = {
            key: text
            for key, text in zip(keys, texts, strict=True)
            if key not in vectors
        }
        if missing:
            print(f"embeddings: {len(missing)} nuevos", file=sys.stderr, flush=True)
            fresh = embed(list(missing.values()), dimensions)
            for key, vector in zip(missing, fresh, strict=True):
                store(EMBEDDING_CACHE, vectors, key, vector)
        return [vectors[key] for key in keys]

    return lookup


class RerankLog(NamedTuple):
    seconds: list[float]
    overhead: list[float]
    failures: list[str]


def retrying[Result](
    call: Callable[[], Result], errors: tuple[type[Exception], ...]
) -> Result:
    for attempt in range(1, RETRY_ATTEMPTS + 1):
        try:
            return call()
        except errors as error:
            if attempt == RETRY_ATTEMPTS:
                raise
            print(
                f"{type(error).__name__}, reintento en {RETRY_SECONDS} s",
                file=sys.stderr,
                flush=True,
            )
            time.sleep(RETRY_SECONDS)
    raise AssertionError("unreachable")


def cached_rerank(rerank: Reranker, log: RerankLog) -> Reranker:
    rankings = load_cache(RERANK_CACHE)

    def call(query: str, documents: list[str], top_n: int) -> dict[str, Any]:
        def timed() -> dict[str, Any]:
            started = time.perf_counter()
            indices = rerank(query, documents, top_n)
            return {"indices": indices, "seconds": time.perf_counter() - started}

        try:
            return retrying(timed, search.RERANK_ERRORS)
        except search.RERANK_ERRORS:
            log.failures.append(query)
            raise

    def lookup(query: str, documents: list[str], top_n: int) -> list[int]:
        started = time.perf_counter()
        key = cache_key(RERANK_MODEL, str(top_n), query, *documents)
        if key not in rankings:
            store(RERANK_CACHE, rankings, key, call(query, documents, top_n))
        log.seconds.append(rankings[key]["seconds"])
        log.overhead.append(time.perf_counter() - started)
        return rankings[key]["indices"]

    return lookup

    return lookup


def corpus_documents() -> Iterator[Document]:
    for path in sorted(CORPUS.rglob("*.md")):
        relative = path.relative_to(CORPUS).as_posix()
        meta, body = read_markdown(path)
        area = relative.split("/")[0]
        if area == "issues":
            title, content = meta["title"], f"# {meta['title']}\n\n{body}"
        elif area == "drive":
            title, content = meta["title"], body
        else:
            title, content = markdown_title(body, relative), body
        yield Document(
            relative, title, f"demo/teselia/{relative}", content, CORPUS_DATE
        )


def rival_documents() -> Iterator[Document]:
    for path in sorted(RIVAL.glob("*.md")):
        relative = f"{RIVAL.name}/{path.name}"
        content = path.read_text(encoding="utf-8")
        yield Document(
            relative,
            markdown_title(content, relative),
            f"demo/{relative}",
            content,
            CORPUS_DATE,
        )


def index_rival(connection: Connection, embed: Embedder) -> None:
    organization_id = connection.execute(
        "INSERT INTO organizations (name) VALUES ('evals rival') RETURNING id"
    ).fetchone()[0]
    connection_id = index_db.upsert_connection(
        connection, organization_id, "github", "evals", index_db.RECONCILE_INTERVAL
    )
    documents = list(rival_documents())
    index_db.upsert_documents(connection, organization_id, connection_id, documents)
    index_db.replace_principal_access(
        connection,
        organization_id,
        connection_id,
        Grantee("public", "public", "public"),
        [document.external_id for document in documents],
    )
    indexing.index_pending(connection, connection_id, embed)


def source_of(path: str) -> str:
    return "google_drive" if path.startswith("drive/") else "github"


def is_public(path: str) -> bool:
    area, name, *_ = path.split("/")
    return area in {"github", "issues"} and not repositories()[name]["private"]


def build_index(connection: Connection, embed: Embedder) -> list[Persona]:
    organization_id = connection.execute(
        "INSERT INTO organizations (name) VALUES ('evals') RETURNING id"
    ).fetchone()[0]
    personas = []
    for offset, key in enumerate(people()):
        github_user_id = FIRST_GITHUB_USER_ID - offset
        google_email = f"{key}@evals.invalid"
        user_id = ensure_github_user(
            connection, github_user_id, key, people()[key]["name"]
        )
        add_member(connection, organization_id, user_id, "member")
        link_google_email(connection, user_id, google_email)
        context = Context(
            user_id=user_id,
            github_user_id=github_user_id,
            organization_id=organization_id,
            role="member",
        )
        personas.append(Persona(key, github_user_id, google_email, context))
    documents = list(corpus_documents())
    for source in ("github", "google_drive"):
        connection_id = index_db.upsert_connection(
            connection, organization_id, source, "evals", index_db.RECONCILE_INTERVAL
        )
        paths = [
            document.external_id
            for document in documents
            if source_of(document.external_id) == source
        ]
        index_db.upsert_documents(
            connection,
            organization_id,
            connection_id,
            [document for document in documents if document.external_id in paths],
        )
        for persona in personas:
            reader = (
                str(persona.github_user_id)
                if source == "github"
                else persona.google_email
            )
            index_db.replace_principal_access(
                connection,
                organization_id,
                connection_id,
                Grantee("user", reader, persona.key),
                [
                    path
                    for path in paths
                    if not is_public(path) and can_read(persona.key, path)
                ],
            )
        index_db.replace_principal_access(
            connection,
            organization_id,
            connection_id,
            Grantee("public", "public", "public"),
            [path for path in paths if is_public(path)],
        )
        indexing.index_pending(connection, connection_id, embed)
    index_rival(connection, embed)
    return personas


def chunk_documents(
    connection: Connection,
    context: Context,
    question: str,
    embed: Embedder,
    rerank: Reranker,
) -> list[str]:
    with organization_scope(connection, context.organization_id):
        hits = search.search(
            connection, context, question, CANDIDATE_CHUNKS, embed, rerank
        )
        paths = dict(
            connection.execute(
                "SELECT id, external_id FROM documents WHERE id = ANY(%s)",
                ([hit.document_id for hit in hits],),
            ).fetchall()
        )
    return [paths[hit.document_id] for hit in hits]


def run_configuration() -> dict[str, Any]:
    def git(*arguments: str) -> str:
        return subprocess.run(
            ["git", *arguments], cwd=ROOT, capture_output=True, text=True, check=True
        ).stdout.strip()

    corpus = hashlib.sha256()
    for path in sorted(CORPUS.rglob("*")):
        if path.is_file():
            corpus.update(
                path.relative_to(CORPUS).as_posix().encode() + path.read_bytes()
            )
    return {
        "commit": git("rev-parse", "--short", "HEAD")
        + ("+cambios" if git("status", "--porcelain") else ""),
        "embedding_model": EMBEDDING_MODEL,
        "search": search.SEARCH_STRATEGY,
        "chunking": CHUNKING_STRATEGY,
        "chunk_size": CHUNK_SIZE,
        "chunk_overlap": CHUNK_OVERLAP,
        "candidate_chunks": CANDIDATE_CHUNKS,
        "dataset": hashlib.sha256(QUESTIONS.read_bytes()).hexdigest()[:12],
        "corpus": corpus.hexdigest()[:12],
    }


def milliseconds(samples: list[float]) -> dict[str, float]:
    return {
        "p50": round(statistics.median(samples) * 1000),
        "p95": round(statistics.quantiles(samples, n=20)[-1] * 1000),
    }


def evaluate(quick: bool = False) -> dict[str, Any]:
    embed = cached(llm.embed)
    log = RerankLog([], [], [])
    rerank = cached_rerank(llm.rerank, log)
    search_seconds = []
    cases = json.loads(QUESTIONS.read_text(encoding="utf-8"))
    if quick:
        cases = stratified(cases, QUICK_QUOTAS, QUICK_SEED)
    results = []
    with psycopg.connect(DATABASE_URL) as connection:
        personas = {persona.key: persona for persona in build_index(connection, embed)}
        for case in cases:
            overhead = len(log.overhead)
            started = time.perf_counter()
            chunks = chunk_documents(
                connection,
                personas[case["persona"]].context,
                case["question"],
                embed,
                rerank,
            )
            search_seconds.append(
                time.perf_counter() - started - sum(log.overhead[overhead:])
            )
            ranked = list(dict.fromkeys(chunks))
            leaks = [path for path in ranked if not can_read(case["persona"], path)]
            result = {
                "id": case["id"],
                "persona": case["persona"],
                "kind": case["kind"],
                "ranked": ranked[:10],
                "leaks": leaks,
            }
            if case["kind"] in ANSWERED:
                result |= scores(chunks, set(case["expected"]))
            if case["kind"] == "outdated":
                result["outdated_first"] = outdated_first(
                    ranked, set(case["expected"]), set(case["outdated"])
                )
            results.append(result)
        connection.rollback()
    answered = [result for result in results if result["kind"] in ANSWERED]
    groups = {"global": answered}
    for field in ("persona", "kind"):
        for value in sorted({result[field] for result in answered}):
            groups[value] = [result for result in answered if result[field] == value]
    return {
        "date": datetime.now(UTC).isoformat(timespec="seconds"),
        "config": run_configuration() | {"questions": len(cases)},
        "metrics": {name: mean(group) for name, group in groups.items()},
        "leaks": sum(len(result["leaks"]) for result in results),
        "outdated_first": [
            result["id"] for result in results if result.get("outdated_first")
        ],
        "latency_ms": {
            "search": milliseconds(search_seconds),
            "rerank": milliseconds(log.seconds) if log.seconds else None,
        },
        "rerank_failures": len(log.failures),
        "questions": results,
    }


def report(run: dict[str, Any]) -> str:
    header = f"{'':10} {'n':>3} " + " ".join(f"{metric:>9}" for metric in METRICS)
    rows = [
        f"{name:10} {values['n']:>3} "
        + " ".join(f"{values[metric]:>9.3f}" for metric in METRICS)
        for name, values in run["metrics"].items()
    ]
    outdated = ", ".join(run["outdated_first"]) or "ninguna"
    latency = run["latency_ms"]
    rerank = latency["rerank"]
    reranker = f"p50 {rerank['p50']} p95 {rerank['p95']}" if rerank else "sin llamadas"
    return "\n".join(
        [
            header,
            *rows,
            f"fugas: {run['leaks']}",
            f"obsoleto antes que el vigente: {outdated}",
            (
                f"latencia (ms): búsqueda p50 {latency['search']['p50']} "
                f"p95 {latency['search']['p95']}; reranker {reranker}"
            ),
            f"fallos del reranker: {run['rerank_failures']}",
        ]
    )


def failures(run: dict[str, Any], threshold: float | None) -> list[str]:
    recall_at_5 = run["metrics"]["global"]["recall@5"]
    return [
        reason
        for reason, failed in (
            (f"{run['leaks']} fugas", run["leaks"]),
            (f"{run['rerank_failures']} fallos del reranker", run["rerank_failures"]),
            (
                f"Recall@5 {recall_at_5} por debajo del umbral {threshold}",
                threshold is not None and recall_at_5 < threshold,
            ),
        )
        if failed
    ]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(prog="python -m ariadna.evals")
    parser.add_argument("--rapido", action="store_true", help="subconjunto por tipo")
    parser.add_argument("--umbral", type=float, help="Recall@5 mínimo")
    arguments = parser.parse_args()
    run = evaluate(arguments.rapido)
    RUNS.mkdir(parents=True, exist_ok=True)
    path = RUNS / f"{datetime.now(UTC):%Y%m%d-%H%M%S}.json"
    path.write_text(
        json.dumps(run, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(report(run))
    print(f"guardado en {path.relative_to(ROOT).as_posix()}")
    if problems := failures(run, arguments.umbral):
        sys.exit("Evals fallidas: " + "; ".join(problems))
