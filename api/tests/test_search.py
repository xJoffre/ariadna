from fastapi.testclient import TestClient

from ariadna import search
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
