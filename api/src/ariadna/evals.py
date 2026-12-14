import hashlib
import json
import math
import subprocess
import sys
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any, NamedTuple

import psycopg
from psycopg import Connection

from ariadna import index_db, indexing, llm, search
from ariadna.accounts import Context
from ariadna.accounts_db import add_member, ensure_github_user, link_google_email
from ariadna.chat import TOP_K as CONTEXT_CHUNKS
from ariadna.config import DATABASE_URL, DEMO_DIR, EMBEDDING_MODEL, ROOT
from ariadna.demo import CORPUS, can_read, people, read_markdown, repositories
from ariadna.github_connector import markdown_title
from ariadna.index_db import Document, Grantee
from ariadna.indexing import Embedder
from ariadna.retrieval import CHUNK_OVERLAP, CHUNK_SIZE, CHUNKING_STRATEGY

QUESTIONS = DEMO_DIR / "questions.json"
RUNS = ROOT / "evals" / "runs"
EMBEDDING_CACHE = ROOT / ".cache" / "embeddings.jsonl"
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


def cached(embed: Embedder) -> Embedder:
    EMBEDDING_CACHE.parent.mkdir(parents=True, exist_ok=True)
    EMBEDDING_CACHE.touch()
    text = EMBEDDING_CACHE.read_text(encoding="utf-8")
    if text and not text.endswith("\n"):
        with EMBEDDING_CACHE.open("a", encoding="utf-8") as cache:
            cache.write("\n")
    vectors = {}
    for line in text.splitlines():
        try:
            key, vector = json.loads(line)
        except ValueError:
            continue
        vectors[key] = vector

    def lookup(texts: list[str], dimensions: int) -> list[list[float]]:
        keys = [
            hashlib.sha256(
                f"{EMBEDDING_MODEL}\n{dimensions}\n{text}".encode()
            ).hexdigest()
            for text in texts
        ]
        missing = {
            key: text
            for key, text in zip(keys, texts, strict=True)
            if key not in vectors
        }
        if missing:
            print(f"embeddings: {len(missing)} nuevos", file=sys.stderr, flush=True)
            fresh = embed(list(missing.values()), dimensions)
            with EMBEDDING_CACHE.open("a", encoding="utf-8") as cache:
                for key, vector in zip(missing, fresh, strict=True):
                    vectors[key] = vector
                    cache.write(json.dumps([key, vector]) + "\n")
        return [vectors[key] for key in keys]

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
    return personas


def chunk_documents(
    connection: Connection, context: Context, question: str, embed: Embedder
) -> list[str]:
    hits = search.search(connection, context, question, CANDIDATE_CHUNKS, embed)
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


def evaluate() -> dict[str, Any]:
    embed = cached(llm.embed)
    cases = json.loads(QUESTIONS.read_text(encoding="utf-8"))
    results = []
    with psycopg.connect(DATABASE_URL) as connection:
        personas = {persona.key: persona for persona in build_index(connection, embed)}
        for case in cases:
            chunks = chunk_documents(
                connection, personas[case["persona"]].context, case["question"], embed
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
        "config": run_configuration(),
        "metrics": {name: mean(group) for name, group in groups.items()},
        "leaks": sum(len(result["leaks"]) for result in results),
        "outdated_first": [
            result["id"] for result in results if result.get("outdated_first")
        ],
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
    return "\n".join(
        [
            header,
            *rows,
            f"fugas: {run['leaks']}",
            f"obsoleto antes que el vigente: {outdated}",
        ]
    )


if __name__ == "__main__":
    run = evaluate()
    RUNS.mkdir(parents=True, exist_ok=True)
    path = RUNS / f"{datetime.now(UTC):%Y%m%d-%H%M%S}.json"
    path.write_text(
        json.dumps(run, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(report(run))
    print(f"guardado en {path.relative_to(ROOT).as_posix()}")
    sys.exit(1 if run["leaks"] else 0)
