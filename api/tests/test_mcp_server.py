import json
from uuid import uuid4

import anyio
from fastapi.testclient import TestClient
from mcp import Client

from ariadna import mcp_server, mcp_tokens
from ariadna.accounts import Context
from ariadna.api import app, database, organization_database

CONTEXT = Context(
    user_id=uuid4(), github_user_id=1, organization_id=uuid4(), role="member"
)


def call(tool: str, arguments: dict):
    async def run():
        async with Client(mcp_server.server) as client:
            return await client.call_tool(tool, arguments)

    return anyio.run(run)


def test_the_tools_act_as_the_token_owner_and_hide_unreadable_documents(
    monkeypatch,
):
    calls = []
    passage = mcp_server.Passage(
        document_id=uuid4(), title="Vacaciones", url="https://docs/v", content="25 días"
    )
    monkeypatch.setattr(mcp_server, "current_context", lambda: CONTEXT)
    monkeypatch.setattr(
        mcp_server, "find", lambda context, query: calls.append(context) or [passage]
    )
    monkeypatch.setattr(
        mcp_server, "read", lambda context, document_id: calls.append(context)
    )

    found = call("search_documents", {"query": "vacaciones"})
    assert [json.loads(block.text)["title"] for block in found.content] == [
        "Vacaciones"
    ]
    hidden = call("read_document", {"document_id": str(uuid4())})
    assert hidden.is_error
    assert "no tienes acceso" in hidden.content[0].text
    assert calls == [CONTEXT, CONTEXT]


def test_a_signed_in_member_gets_a_token_for_the_mcp_server(
    store, signed_in, monkeypatch
):
    monkeypatch.setattr(mcp_tokens, "issue", lambda connection, context: "ariadna_x")
    app.dependency_overrides[database] = lambda: None
    app.dependency_overrides[organization_database] = lambda: None
    ana = signed_in(1)
    ana.put(
        "/session/organization",
        json=ana.post("/organizations", json={"name": "Teselia"}).json(),
    )
    response = ana.post("/mcp/tokens")
    assert response.status_code == 201
    assert response.json() == {
        "token": "ariadna_x",
        "url": "http://localhost:8001/mcp",
        "expires_in_days": 90,
    }
    assert TestClient(app).post("/mcp/tokens").status_code == 401
