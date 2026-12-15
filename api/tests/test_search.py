from uuid import uuid4

from fastapi.testclient import TestClient
from litellm.exceptions import RateLimitError

from ariadna import audit_db, index_db, search
from ariadna.accounts import Context
from ariadna.api import app, database, organization_database

CONTEXT = Context(
    user_id=uuid4(),
    github_user_id=1,
    organization_id=uuid4(),
    role="member",
)


def candidate_rows(contents: list[str]):
    return [
        (uuid4(), uuid4(), f"Title {i}", f"https://example.com/{i}", content, i * 0.1)
        for i, content in enumerate(contents)
    ]


def fake_embed(texts: list[str], dimensions: int) -> list[list[float]]:
    return [[0.1] * dimensions for _ in texts]


def stub_index(monkeypatch, rows):
    requested = []
    monkeypatch.setattr(index_db, "embedding_dimensions", lambda _: 3)
    monkeypatch.setattr(
        index_db,
        "search_chunks",
        lambda _conn, _org, _user, _vec, k: requested.append(k) or rows,
    )
    return requested


def test_search_uses_the_organization_and_user_of_the_session(
    store, signed_in, monkeypatch
):
    asked = []
    monkeypatch.setattr(
        search, "search", lambda _, context, q, k: asked.append((context, q, k)) or []
    )
    app.dependency_overrides[database] = lambda: None
    app.dependency_overrides[organization_database] = lambda: None
    ana = signed_in(1)
    organization = ana.post("/organizations", json={"name": "Teselia"}).json()
    ana.put("/session/organization", json=organization)
    assert ana.get("/search", params={"q": "vacaciones", "k": 3}).json() == []
    context, q, k = asked[0]
    assert (str(context.organization_id), q, k) == (
        organization["organization_id"],
        "vacaciones",
        3,
    )


def test_search_needs_a_session_and_a_bounded_k(store, signed_in):
    app.dependency_overrides[database] = lambda: None
    app.dependency_overrides[organization_database] = lambda: None
    assert TestClient(app).get("/search", params={"q": "x"}).status_code == 401
    ana = signed_in(1)
    ana.put(
        "/session/organization",
        json=ana.post("/organizations", json={"name": "Teselia"}).json(),
    )
    assert ana.get("/search", params={"q": "x", "k": 0}).status_code == 422


def test_search_reranks_candidates_and_trims_to_k(monkeypatch):
    rows = candidate_rows(["a", "b", "c", "d"])
    requested = stub_index(monkeypatch, rows)
    rerank_calls = []

    def fake_rerank(query: str, documents: list[str], top_n: int) -> list[int]:
        rerank_calls.append((query, documents, top_n))
        return [3, 1, 0]

    hits = search.search(
        None, CONTEXT, "vacaciones", 2, embed=fake_embed, rerank=fake_rerank
    )
    assert requested == [search.RERANK_CANDIDATES]
    assert rerank_calls == [("vacaciones", ["a", "b", "c", "d"], 2)]
    assert [hit.content for hit in hits] == ["d", "b"]


def test_search_skips_reranker_when_no_candidates(monkeypatch):
    stub_index(monkeypatch, [])

    def fail_rerank(_query: str, _documents: list[str], _top_n: int) -> list[int]:
        raise AssertionError("rerank should not be called")

    assert (
        search.search(
            None, CONTEXT, "vacaciones", 5, embed=fake_embed, rerank=fail_rerank
        )
        == []
    )


def test_search_falls_back_to_vector_order_on_rate_limit(monkeypatch, caplog):
    rows = candidate_rows(["a", "b", "c"])
    stub_index(monkeypatch, rows)

    def limited_rerank(_query: str, _documents: list[str], _top_n: int) -> list[int]:
        raise RateLimitError(
            "too many requests", llm_provider="voyage", model="voyage/rerank-2.5"
        )

    hits = search.search(
        None, CONTEXT, "vacaciones", 2, embed=fake_embed, rerank=limited_rerank
    )
    assert [hit.content for hit in hits] == ["a", "b"]
    assert any(record.levelname == "WARNING" for record in caplog.records)


def test_too_many_queries_in_a_minute_get_a_429(store, signed_in, monkeypatch):
    monkeypatch.setattr(audit_db, "recent_events", lambda *args: 10)
    monkeypatch.setattr(search, "search", lambda *args: [])
    app.dependency_overrides[database] = lambda: None
    app.dependency_overrides[organization_database] = lambda: None
    ana = signed_in(1)
    ana.put(
        "/session/organization",
        json=ana.post("/organizations", json={"name": "Teselia"}).json(),
    )
    response = ana.get("/search", params={"q": "vacaciones"})
    assert (response.status_code, response.json()) == (429, {"detail": "rate_limited"})
    chat_response = ana.post("/chat", json={"question": "¿vacaciones?"})
    assert chat_response.status_code == 429
