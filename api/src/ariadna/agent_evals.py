import argparse
import json
import statistics
import sys
import time
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import psycopg

from ariadna import actions, agent, chat, evals, index_db, llm, search
from ariadna.accounts import Context
from ariadna.config import DATABASE_URL, ROOT
from ariadna.db import organization_scope
from ariadna.indexing import Embedder
from ariadna.search import Reranker

KINDS = {"multi_hop"}
TARGET_SECONDS = agent.TIME_BUDGET_SECONDS


def tools(
    connection: psycopg.Connection,
    context: Context,
    embed: Embedder,
    rerank: Reranker,
) -> tuple[agent.Searcher, agent.Reader, agent.Proposer]:
    def search_more(query: str) -> list[search.Hit]:
        with organization_scope(connection, context.organization_id):
            return search.search(connection, context, query, chat.TOP_K, embed, rerank)

    def read(document_id: UUID) -> str | None:
        with organization_scope(connection, context.organization_id):
            return index_db.document_content(
                connection, context.organization_id, context.user_id, document_id
            )

    def propose(tool: str, arguments: dict[str, Any]) -> actions.Action:
        with organization_scope(connection, context.organization_id):
            return actions.propose(connection, context, tool, arguments)

    return search_more, read, propose


def run(only: set[str]) -> dict[str, Any]:
    cases = [
        case
        for case in json.loads(evals.QUESTIONS.read_text(encoding="utf-8"))
        if case["kind"] in KINDS and (not only or case["id"] in only)
    ]
    embed = evals.cached(llm.embed)
    log = evals.RerankLog([], [], [])
    rerank = evals.cached_rerank(llm.rerank, log)
    results = []
    with psycopg.connect(DATABASE_URL) as connection:
        personas = {
            persona.key: persona for persona in evals.build_index(connection, embed)
        }
        for case in cases:
            print(f"preguntando {case['id']}", file=sys.stderr, flush=True)
            context = personas[case["persona"]].context
            waited = len(log.overhead)

            search_more, read, propose = tools(connection, context, embed, rerank)

            started = time.perf_counter()
            events = list(
                agent.events(
                    case["question"],
                    search_more(case["question"]),
                    search_more,
                    read,
                    propose,
                )
            )
            elapsed = time.perf_counter() - started
            rerank_wait = sum(log.overhead[waited:]) - sum(log.seconds[waited:])
            sources = next(
                (
                    event.root.sources
                    for event in events
                    if isinstance(event.root, chat.SourcesEvent)
                ),
                [],
            )
            found = {source.url.removeprefix("demo/teselia/") for source in sources}
            results.append(
                {
                    "id": case["id"],
                    "seconds": round(elapsed - rerank_wait, 1),
                    "steps": sum(
                        isinstance(event.root, chat.StepEvent) for event in events
                    ),
                    "covered": set(case["expected"]) <= found,
                    "failed": any(
                        isinstance(event.root, chat.ErrorEvent) for event in events
                    ),
                    "answer": "".join(
                        event.root.text
                        for event in events
                        if isinstance(event.root, chat.TokenEvent)
                    ),
                }
            )
        connection.rollback()
    seconds = [result["seconds"] for result in results]
    return {
        "date": datetime.now(UTC).isoformat(timespec="seconds"),
        "chat_model": llm.CHAT_MODEL,
        "median_seconds": round(statistics.median(seconds), 1),
        "max_seconds": max(seconds),
        "within_target": sum(value < TARGET_SECONDS for value in seconds),
        "covered": sum(result["covered"] for result in results),
        "failed": sum(result["failed"] for result in results),
        "questions": results,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(prog="python -m ariadna.agent_evals")
    parser.add_argument("--preguntas", default="", help="ids separados por comas")
    run_result = run(
        {item for item in parser.parse_args().preguntas.split(",") if item}
    )
    evals.RUNS.mkdir(parents=True, exist_ok=True)
    path = evals.RUNS / f"agente-{datetime.now(UTC):%Y%m%d-%H%M%S}.json"
    path.write_text(
        json.dumps(run_result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    for result in run_result["questions"]:
        print(
            f"{result['id']}: {result['seconds']} s, {result['steps']} pasos,"
            f" {'cubre' if result['covered'] else 'NO cubre'} lo esperado"
            f"{', FALLO' if result['failed'] else ''}"
        )
    total = len(run_result["questions"])
    print(
        f"mediana {run_result['median_seconds']} s, máximo {run_result['max_seconds']} s;"
        f" {run_result['within_target']} de {total} en menos de {TARGET_SECONDS} s;"
        f" {run_result['covered']} de {total} cubren lo esperado; {run_result['failed']} fallos"
    )
    print(f"guardado en {path.relative_to(ROOT).as_posix()}")
