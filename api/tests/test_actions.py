from uuid import uuid4

from fastapi.testclient import TestClient

from ariadna import actions
from ariadna.accounts import AccessDenied
from ariadna.api import app, database, organization_database


def test_the_action_routes_act_for_the_session_user(store, signed_in, monkeypatch):
    approvals = []

    def approve(scoped, context, action_id, executors):
        approvals.append((context.user_id, action_id))
        raise AccessDenied("action_not_pending")

    def reject(connection, context, action_id):
        raise AccessDenied("action_not_found")

    monkeypatch.setattr(actions, "approve", approve)
    monkeypatch.setattr(actions, "reject", reject)
    app.dependency_overrides[database] = lambda: None
    app.dependency_overrides[organization_database] = lambda: None
    ana = signed_in(1)
    ana.put(
        "/session/organization",
        json=ana.post("/organizations", json={"name": "Teselia"}).json(),
    )
    action_id = uuid4()
    assert ana.post(f"/actions/{action_id}/approve").status_code == 409
    assert approvals == [(store.users[1], action_id)]
    assert ana.post(f"/actions/{action_id}/reject").status_code == 404
    assert TestClient(app).post(f"/actions/{action_id}/approve").status_code == 401
