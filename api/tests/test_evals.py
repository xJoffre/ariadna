import math

import pytest
from litellm.exceptions import RateLimitError

from ariadna import evals
from ariadna.evals import (
    corpus_documents,
    ndcg,
    outdated_first,
    recall,
    reciprocal_rank,
    scores,
)

RANKED = ["a", "b", "c", "d"]


def test_recall_counts_expected_documents_within_the_cutoff():
    assert recall(RANKED, {"b", "z"}, 1) == 0
    assert recall(RANKED, {"b", "z"}, 3) == 0.5


def test_reciprocal_rank_uses_the_first_expected_document():
    assert reciprocal_rank(RANKED, {"c", "b"}) == 0.5
    assert reciprocal_rank(RANKED, {"z"}) == 0


def test_ndcg_is_one_for_a_perfect_ranking_and_discounts_lower_positions():
    assert ndcg(RANKED, {"a", "b"}, 5) == 1
    assert ndcg(RANKED, {"b"}, 5) == pytest.approx(1 / math.log2(3))


def test_context_recall_only_counts_the_chunks_the_chat_receives():
    chunks = ["a"] * 6 + ["b"]
    assert scores(chunks, {"b"})["recall@3"] == 1
    assert scores(chunks, {"b"})["context_recall"] == 0


def test_outdated_first_flags_an_outdated_document_above_the_current_one():
    assert outdated_first(["x", "old", "new"], {"new"}, {"old"})
    assert not outdated_first(["new", "old"], {"new"}, {"old"})


def test_scores_cover_every_reported_metric():
    assert set(scores(RANKED, {"a"})) == {
        "recall@1",
        "recall@3",
        "recall@5",
        "recall@10",
        "mrr",
        "ndcg@5",
        "context_recall",
    }


def test_corpus_documents_mirror_what_the_connectors_index():
    documents = {document.external_id: document for document in corpus_documents()}
    issue = next(path for path in documents if path.startswith("issues/"))
    assert documents[issue].content.startswith(f"# {documents[issue].title}\n\n")
    assert not any(
        document.content.startswith("+++") for document in documents.values()
    )


def test_cache_survives_a_half_written_line(tmp_path, monkeypatch):
    cache = tmp_path / "embeddings.jsonl"
    monkeypatch.setattr(evals, "EMBEDDING_CACHE", cache)
    calls = []

    def embed(texts: list[str], dimensions: int) -> list[list[float]]:
        calls.append(texts)
        return [[float(len(text))] for text in texts]

    evals.cached(embed)(["a"], 1)
    with cache.open("a", encoding="utf-8") as file:
        file.write('["cortada", [1.0')
    assert evals.cached(embed)(["a", "bb"], 1) == [[1.0], [2.0]]
    assert evals.cached(embed)(["bb"], 1) == [[2.0]]
    assert calls == [["a"], ["bb"]]


def test_cached_rerank_retries_rate_limits_and_records_failures(tmp_path, monkeypatch):
    monkeypatch.setattr(evals, "RERANK_CACHE", tmp_path / "rerank.jsonl")
    monkeypatch.setattr(evals, "RETRY_SECONDS", 0)
    monkeypatch.setattr(evals, "RETRY_ATTEMPTS", 2)
    limited = RateLimitError("limit", llm_provider="voyage", model="rerank")
    answers = iter([limited, [1, 0]])
    calls = []

    def flaky(query: str, documents: list[str], top_n: int) -> list[int]:
        calls.append(query)
        answer = next(answers)
        if isinstance(answer, Exception):
            raise answer
        return answer

    log = evals.RerankLog([], [], [])
    rerank = evals.cached_rerank(flaky, log)
    assert rerank("q", ["a", "b"], 2) == [1, 0]
    assert rerank("q", ["a", "b"], 2) == [1, 0]
    assert (calls, log.failures, len(log.seconds)) == (["q", "q"], [], 2)

    def broken(query: str, documents: list[str], top_n: int) -> list[int]:
        raise limited

    with pytest.raises(RateLimitError):
        evals.cached_rerank(broken, log)("otra", ["a"], 1)
    assert log.failures == ["otra"]


def test_quick_subset_keeps_every_kind_in_its_quota():
    cases = [
        {"id": f"{k}-{n}", "kind": k} for k in evals.QUICK_QUOTAS for n in range(20)
    ]
    subset = evals.stratified(cases, evals.QUICK_QUOTAS, evals.QUICK_SEED)
    assert subset == evals.stratified(cases, evals.QUICK_QUOTAS, evals.QUICK_SEED)
    assert len(subset) == sum(evals.QUICK_QUOTAS.values())


def test_a_run_fails_on_leaks_reranker_failures_or_low_recall():
    run = {"leaks": 0, "rerank_failures": 0, "metrics": {"global": {"recall@5": 0.96}}}
    assert evals.failures(run, 0.95) == []
    assert evals.failures(run, None) == []
    assert len(evals.failures(run | {"leaks": 1}, 0.97)) == 2
