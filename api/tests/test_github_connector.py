import base64
from uuid import uuid4

import httpx
import pytest

from ariadna import github, github_connector
from ariadna.accounts import AccessDenied, Context
from ariadna.index_db import Grantee

REPOSITORY = {
    "id": 7,
    "full_name": "teselia/turnos",
    "html_url": "https://github.com/teselia/turnos",
    "default_branch": "main",
    "has_issues": True,
    "private": True,
}

RESPONSES = {
    "/repos/teselia/turnos/commits/main": {
        "commit": {"committer": {"date": "2026-12-01T10:00:00Z"}}
    },
    "/repos/teselia/turnos/git/trees/main": {
        "truncated": False,
        "tree": [
            {"type": "blob", "path": "README.md", "sha": "a"},
            {"type": "blob", "path": "docs/Despliegues.MD", "sha": "b"},
            {"type": "blob", "path": "logo.png", "sha": "c"},
            {"type": "tree", "path": "docs", "sha": "d"},
        ],
    },
    "/repos/teselia/turnos/git/blobs/a": {
        "content": base64.b64encode(b"Intro\n# Turnos\nTexto").decode()
    },
    "/repos/teselia/turnos/git/blobs/b": {
        "content": base64.b64encode("sin título".encode()).decode()
    },
    "/repos/teselia/turnos/issues": [
        {
            "number": 3,
            "title": "Error en recordatorios",
            "body": None,
            "html_url": "https://github.com/teselia/turnos/issues/3",
            "updated_at": "2026-12-02T09:00:00Z",
        },
        {
            "number": 4,
            "title": "Un pull request",
            "body": "x",
            "html_url": "https://github.com/teselia/turnos/pull/4",
            "updated_at": "2026-12-02T09:00:00Z",
            "pull_request": {},
        },
    ],
    "/repos/teselia/turnos/collaborators": [
        {"id": 11, "login": "ana"},
        {"id": 12, "login": "luis"},
    ],
}


def fake_github() -> httpx.Client:
    return httpx.Client(
        base_url=github.API_URL,
        transport=httpx.MockTransport(
            lambda request: httpx.Response(200, json=RESPONSES[request.url.path])
        ),
    )


def test_repository_documents_are_its_markdown_files_and_issues():
    with fake_github() as client:
        documents = list(github_connector.repository_documents(client, REPOSITORY))
    assert [(d.external_id, d.title, d.url) for d in documents] == [
        (
            "7:file:README.md",
            "Turnos",
            "https://github.com/teselia/turnos/blob/main/README.md",
        ),
        (
            "7:file:docs/Despliegues.MD",
            "docs/Despliegues.MD",
            "https://github.com/teselia/turnos/blob/main/docs/Despliegues.MD",
        ),
        (
            "7:issue:3",
            "teselia/turnos#3 Error en recordatorios",
            "https://github.com/teselia/turnos/issues/3",
        ),
    ]
    assert documents[2].content == "# Error en recordatorios\n\n"


def test_a_private_repository_is_readable_only_by_its_collaborators():
    with fake_github() as client:
        grantees = github_connector.repository_grantees(client, REPOSITORY)
    assert grantees == [Grantee("user", "11", "ana"), Grantee("user", "12", "luis")]


def test_a_public_repository_is_readable_by_everyone():
    with fake_github() as client:
        grantees = github_connector.repository_grantees(
            client, {**REPOSITORY, "private": False}
        )
    assert grantees == [github_connector.PUBLIC]


@pytest.mark.parametrize(
    ("account", "is_admin", "owns"),
    [
        ({"type": "User", "id": 11, "login": "ana"}, False, True),
        ({"type": "User", "id": 99, "login": "otra"}, False, False),
        ({"type": "Organization", "id": 50, "login": "teselia"}, True, True),
        ({"type": "Organization", "id": 50, "login": "teselia"}, False, False),
    ],
)
def test_only_the_account_owner_or_an_organization_admin_owns_the_installation(
    monkeypatch, account, is_admin, owns
):
    monkeypatch.setattr(github, "installation_account", lambda _: account)
    monkeypatch.setattr(github, "is_organization_admin", lambda *_: is_admin)
    assert github_connector.owns_installation(1, 11) is owns


def test_a_member_cannot_connect_github():
    context = Context(
        user_id=uuid4(), github_user_id=11, organization_id=uuid4(), role="member"
    )
    with pytest.raises(AccessDenied) as denied:
        github_connector.connect(None, context, 1, "state")
    assert denied.value.reason == "not_allowed"
