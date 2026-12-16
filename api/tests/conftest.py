from collections.abc import Callable
from datetime import datetime
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from ariadna import accounts, audit_db
from ariadna.accounts import Membership, Session
from ariadna.api import SESSION_COOKIE, account_store, app


class InMemoryAccountStore:
    def __init__(self) -> None:
        self.users: dict[int, UUID] = {}
        self.organizations: dict[UUID, str] = {}
        self.roles: dict[tuple[UUID, UUID], str] = {}
        self.sessions: dict[bytes, tuple[UUID, UUID | None]] = {}
        self.credentials: dict[tuple[UUID, str], dict] = {}
        self.emails: dict[str, UUID] = {}

    def upsert_github_user(self, github_user_id: int, email: str, name: str) -> UUID:
        user_id = self.users.setdefault(github_user_id, uuid4())
        self.emails[email] = user_id
        return user_id

    def user_id_by_email(self, email: str) -> UUID | None:
        return self.emails.get(email)

    def save_credentials(self, user_id: UUID, provider: str, tokens: dict) -> None:
        self.credentials[(user_id, provider)] = tokens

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


@pytest.fixture
def signed_in(store: InMemoryAccountStore) -> Callable[[int], TestClient]:
    def client_for(github_user_id: int) -> TestClient:
        client = TestClient(app)
        token = accounts.sign_in(
            store, github_user_id, f"persona{github_user_id}@teselia.example", "Persona"
        )
        client.cookies.set(SESSION_COOKIE, token)
        return client

    return client_for


@pytest.fixture(autouse=True)
def quiet_audit_log(monkeypatch):
    monkeypatch.setattr(audit_db, "recent_events", lambda *args: 0)
    monkeypatch.setattr(audit_db, "record", lambda *args: None)
