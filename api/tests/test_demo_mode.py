from uuid import uuid4

from fastapi.testclient import TestClient

from ariadna import accounts, api
from ariadna.api import app, database, organization_database

PERSONA = ("Pablo Herrero (Plataforma)", "pablo@teselia.example")


def test_a_visitor_enters_as_a_persona_and_cannot_write(store, monkeypatch):
    monkeypatch.setattr(api, "DEMO_PERSONAS", [PERSONA])
    monkeypatch.setattr(api, "DEMO_MODE", True)
    app.dependency_overrides[database] = lambda: None
    app.dependency_overrides[organization_database] = lambda: None
    accounts.sign_in(store, 7, PERSONA[1], "Pablo")
    visitor = TestClient(app)

    assert visitor.get("/auth/demo").json() == [{"index": 0, "name": PERSONA[0]}]
    assert visitor.post("/auth/demo/3").status_code == 404
    assert visitor.post("/auth/demo/0").status_code == 204
    profile = visitor.get("/me").json()
    assert profile["demo"] is True
    assert profile["user_id"] == str(store.users[7])

    blocked = [
        visitor.post("/organizations", json={"name": "Otra"}),
        visitor.post("/mcp/tokens"),
        visitor.post(f"/actions/{uuid4()}/approve"),
        visitor.get("/connections/slack/install", follow_redirects=False),
    ]
    assert [response.status_code for response in blocked] == [403] * 4
    assert {response.json()["detail"] for response in blocked} == {"demo_read_only"}


def test_without_personas_there_is_no_demo_entry(store):
    assert TestClient(app).get("/auth/demo").json() == []
    assert TestClient(app).post("/auth/demo/0").status_code == 404


def test_the_demo_agent_only_gets_the_read_tools():
    from ariadna import agent

    names = [tool["function"]["name"] for tool in agent.READ_TOOLS]
    assert names == [agent.SEARCH_TOOL, agent.READ_TOOL]
