import hashlib
import hmac
import json

import pytest
from fastapi.testclient import TestClient

from ariadna import github_connector
from ariadna.api import app, database

SECRET = b"webhook-secret"
REPOSITORY = {"id": 7, "default_branch": "main"}


@pytest.fixture
def received(monkeypatch):
    calls = []
    app.dependency_overrides[database] = lambda: None
    monkeypatch.setattr(
        github_connector,
        "handle_webhook",
        lambda _, event, delivery, payload: calls.append((event, delivery)) or 1,
    )
    yield calls
    app.dependency_overrides.clear()


def deliver(body: bytes, signature: str | None) -> tuple[int, dict]:
    headers = {"X-GitHub-Event": "push", "X-GitHub-Delivery": "d-1"}
    if signature is not None:
        headers["X-Hub-Signature-256"] = signature
    response = TestClient(app).post("/webhooks/github", content=body, headers=headers)
    return response.status_code, response.json()


def sign(body: bytes) -> str:
    return "sha256=" + hmac.new(SECRET, body, hashlib.sha256).hexdigest()


def test_a_correctly_signed_delivery_is_accepted(received):
    body = json.dumps({"installation": {"id": 1}}).encode()
    assert deliver(body, sign(body)) == (202, {"jobs": 1})
    assert received == [("push", "d-1")]


@pytest.mark.parametrize("signature", [None, "sha256=forged", sign(b"another body")])
def test_a_delivery_with_a_bad_signature_is_rejected(received, signature):
    body = json.dumps({"installation": {"id": 1}}).encode()
    assert deliver(body, signature) == (401, {"detail": "invalid_signature"})
    assert received == []


@pytest.mark.parametrize(
    ("event", "payload", "expected"),
    [
        (
            "push",
            {"ref": "refs/heads/main", "repository": REPOSITORY},
            (github_connector.SYNC_REPOSITORY, {"repository_id": 7}),
        ),
        ("push", {"ref": "refs/heads/feature", "repository": REPOSITORY}, None),
        (
            "issues",
            {"repository": REPOSITORY},
            (github_connector.SYNC_REPOSITORY, {"repository_id": 7}),
        ),
        (
            "member",
            {"repository": REPOSITORY},
            (github_connector.SYNC_ACCESS, {"repository_id": 7}),
        ),
        (
            "team",
            {"action": "removed_from_repository", "repository": REPOSITORY},
            (github_connector.SYNC_ACCESS, {"repository_id": 7}),
        ),
        ("membership", {"action": "removed"}, (github_connector.SYNC_ACCESS, {})),
        (
            "organization",
            {"action": "member_removed"},
            (github_connector.SYNC_ACCESS, {}),
        ),
        (
            "installation_repositories",
            {},
            (github_connector.SYNC_INSTALLATION, {}),
        ),
        ("star", {"repository": REPOSITORY}, None),
    ],
)
def test_each_event_queues_the_sync_it_needs(event, payload, expected):
    assert github_connector.webhook_job(event, payload) == expected
