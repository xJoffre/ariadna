from contextlib import nullcontext
from uuid import uuid4

import pytest

from ariadna import credentials, github, writes
from ariadna.accounts import Context

CONTEXT = Context(
    user_id=uuid4(), github_user_id=1, organization_id=uuid4(), role="member"
)
ISSUE = {"repository": "teselia/turnos", "title": "Fallas", "body": "Revisar"}


def scoped():
    return nullcontext(None)


def test_an_expired_github_token_is_refreshed_and_saved_before_the_issue(
    monkeypatch,
):
    saved, created = [], []
    stored = {"access_token": "old", "refresh_token": "r1", "expires_at": 0}
    renewed = {"access_token": "new", "refresh_token": "r2", "expires_at": 9e9}
    monkeypatch.setattr(credentials, "load", lambda *_: stored)
    monkeypatch.setattr(credentials, "save", lambda *args: saved.append(args[3]))
    monkeypatch.setattr(
        github,
        "user_tokens",
        lambda fields: renewed if fields["refresh_token"] == "r1" else None,
    )

    def create_issue(token, repository, title, body):
        created.append((token, repository, title))
        return {"url": "https://github.com/teselia/turnos/issues/1", "number": 1}

    monkeypatch.setattr(github, "create_issue", create_issue)
    result = writes.create_github_issue(scoped, CONTEXT, ISSUE)
    assert saved == [renewed]
    assert created == [("new", "teselia/turnos", "Fallas")]
    assert result["number"] == 1


def test_a_write_without_credentials_or_with_a_bad_repository_fails(monkeypatch):
    monkeypatch.setattr(credentials, "load", lambda *_: None)
    with pytest.raises(RuntimeError, match="not connected"):
        writes.post_slack_message(scoped, CONTEXT, {"channel": "#g", "text": "Hola"})
    with pytest.raises(ValueError, match="invalid repository"):
        writes.create_github_issue(scoped, CONTEXT, {**ISSUE, "repository": "../x"})
