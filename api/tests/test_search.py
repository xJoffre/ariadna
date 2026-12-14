from uuid import uuid4

from fastapi.testclient import TestClient

from ariadna import index_db, search
from ariadna.accounts import Context
from ariadna.api import app, database


def test_search_uses_the_organization_and_user_of_the_session(
    store, signed_in, monkeypatch
):
    asked = []
    monkeypatch.setattr(
        search, "search", lambda _, context, q, k: asked.append((context, q, k)) or []
    )
    app.dependency_overrides[database] = lambda: None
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
    assert TestClient(app).get("/search", params={"q": "x"}).status_code == 401
    ana = signed_in(1)
    ana.put(
        "/session/organization",
        json=ana.post("/organizations", json={"name": "Teselia"}).json(),
    )
    assert ana.get("/search", params={"q": "x", "k": 0}).status_code == 422


def test_search_passes_query_and_returns_score(monkeypatch):
    calls = []
    chunk_id, document_id = uuid4(), uuid4()
    organization_id, user_id = uuid4(), uuid4()
    monkeypatch.setattr(index_db, "embedding_dimensions", lambda _: 2)
    monkeypatch.setattr(
        index_db,
        "search_chunks",
        lambda conn, org, usr, q, vec, k: (
            calls.append((conn, org, usr, q, vec, k))
            or [(chunk_id, document_id, "Guía", "https://g", "texto", 0.032)]
        ),
    )
    context = Context(
        organization_id=organization_id,
        user_id=user_id,
        github_user_id=None,
        role="member",
    )
    hits = search.search(
        None, context, "vacaciones", 4, embed=lambda texts, dims: [[0.5, 0.5]]
    )
    assert calls == [(None, organization_id, user_id, "vacaciones", [0.5, 0.5], 4)]
    assert hits == [
        search.Hit(
            chunk_id=chunk_id,
            document_id=document_id,
            title="Guía",
            url="https://g",
            content="texto",
            score=0.032,
        )
    ]
