from datetime import datetime
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from ariadna import accounts, github
from ariadna.accounts import Membership, Session
from ariadna.api import SESSION_COOKIE, STATE_COOKIE, account_store, app


class InMemoryAccountStore:
    def __init__(self) -> None:
        self.users: dict[int, UUID] = {}
        self.organizations: dict[UUID, str] = {}
        self.roles: dict[tuple[UUID, UUID], str] = {}
        self.sessions: dict[bytes, tuple[UUID, UUID | None]] = {}

    def upsert_github_user(self, github_user_id: int, email: str, name: str) -> UUID:
        return self.users.setdefault(github_user_id, uuid4())

    def create_session(
        self, token_hash: bytes, user_id: UUID, expires_at: datetime
    ) -> None:
        self.sessions[token_hash] = (user_id, None)

    def find_session(self, token_hash: bytes) -> Session | None:
        if token_hash not in self.sessions:
            return None
        user_id, organization_id = self.sessions[token_hash]
        github_user_id = next(
            github_id for github_id, id_ in self.users.items() if id_ == user_id
        )
        return Session(
            user_id=user_id,
            github_user_id=github_user_id,
            organization_id=organization_id,
            role=self.roles.get((organization_id, user_id)),
        )

    def set_session_organization(
        self, token_hash: bytes, organization_id: UUID
    ) -> None:
        self.sessions[token_hash] = (self.sessions[token_hash][0], organization_id)

    def delete_session(self, token_hash: bytes) -> None:
        self.sessions.pop(token_hash, None)

    def memberships(self, user_id: UUID) -> list[Membership]:
        return sorted(
            (
                Membership(
                    organization_id=organization_id,
                    name=self.organizations[organization_id],
                    role=role,
                )
                for (organization_id, member_id), role in self.roles.items()
                if member_id == user_id
            ),
            key=lambda membership: membership.name,
        )

    def create_organization(self, name: str, owner_id: UUID) -> UUID:
        organization_id = uuid4()
        self.organizations[organization_id] = name
        self.roles[(organization_id, owner_id)] = "owner"
        return organization_id


@pytest.fixture
def store():
    store = InMemoryAccountStore()
    app.dependency_overrides[account_store] = lambda: store
    yield store
    app.dependency_overrides.clear()


def signed_in(store: InMemoryAccountStore, github_user_id: int) -> TestClient:
    client = TestClient(app)
    token = accounts.sign_in(
        store, github_user_id, f"persona{github_user_id}@teselia.example", "Persona"
    )
    client.cookies.set(SESSION_COOKIE, token)
    return client


def test_user_of_two_organizations_works_in_the_selected_one(store):
    ana = signed_in(store, 1)
    first = ana.post("/organizations", json={"name": "Teselia"}).json()
    second = ana.post("/organizations", json={"name": "Nubaria"}).json()
    assert ana.get("/organization").json() == {"detail": "no_organization_selected"}
    for organization in (first, second):
        assert ana.put("/session/organization", json=organization).status_code == 200
        current = ana.get("/organization").json()
        assert (current["organization_id"], current["role"]) == (
            organization["organization_id"],
            "owner",
        )
    names = {item["name"] for item in ana.get("/me").json()["organizations"]}
    assert names == {"Teselia", "Nubaria"}


def test_an_organization_without_membership_cannot_be_selected(store):
    foreign = signed_in(store, 2).post("/organizations", json={"name": "Ajena"}).json()
    response = signed_in(store, 1).put("/session/organization", json=foreign)
    assert (response.status_code, response.json()) == (403, {"detail": "not_a_member"})


def test_requests_without_a_session_are_rejected(store):
    response = TestClient(app).get("/organization")
    assert (response.status_code, response.json()) == (401, {"detail": "not_signed_in"})


def test_logout_deletes_the_session(store):
    assert signed_in(store, 1).post("/auth/logout").status_code == 204
    assert not store.sessions


def test_login_redirects_to_github_with_the_state_it_remembers():
    response = TestClient(app).get("/auth/login", follow_redirects=False)
    location = response.headers["location"]
    assert location.startswith(github.AUTHORIZE_URL)
    assert f"state={response.cookies[STATE_COOKIE]}" in location


def test_callback_rejects_a_forged_state(store):
    client = TestClient(app)
    client.cookies.set(STATE_COOKIE, "expected")
    response = client.get(
        "/auth/callback",
        params={"code": "any", "state": "forged"},
        follow_redirects=False,
    )
    assert (response.status_code, response.json()) == (
        400,
        {"detail": "invalid_oauth_state"},
    )
