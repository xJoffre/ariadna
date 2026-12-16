import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any, Protocol
from uuid import UUID

from pydantic import BaseModel

SESSION_TTL = timedelta(days=7)


class Membership(BaseModel, frozen=True):
    organization_id: UUID
    name: str
    role: str


class Session(BaseModel, frozen=True):
    user_id: UUID
    github_user_id: int | None
    organization_id: UUID | None
    role: str | None


class Context(BaseModel, frozen=True):
    user_id: UUID
    github_user_id: int | None
    organization_id: UUID
    role: str


class Profile(BaseModel, frozen=True):
    user_id: UUID
    organization_id: UUID | None
    organizations: list[Membership]
    demo: bool


class AccessDenied(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class AccountStore(Protocol):
    def upsert_github_user(
        self, github_user_id: int, email: str, name: str
    ) -> UUID: ...

    def save_credentials(
        self, user_id: UUID, provider: str, tokens: dict[str, Any]
    ) -> None: ...

    def user_id_by_email(self, email: str) -> UUID | None: ...

    def create_session(
        self, token_hash: bytes, user_id: UUID, expires_at: datetime
    ) -> None: ...

    def find_session(self, token_hash: bytes) -> Session | None: ...

    def set_session_organization(
        self, token_hash: bytes, organization_id: UUID
    ) -> None: ...

    def delete_session(self, token_hash: bytes) -> None: ...

    def memberships(self, user_id: UUID) -> list[Membership]: ...

    def create_organization(self, name: str, owner_id: UUID) -> UUID: ...


def hash_token(token: str) -> bytes:
    return hashlib.sha256(token.encode()).digest()


def sign_in(
    store: AccountStore,
    github_user_id: int,
    email: str,
    name: str,
    tokens: dict[str, Any] | None = None,
) -> str:
    user_id = store.upsert_github_user(github_user_id, email.lower(), name)
    if tokens:
        store.save_credentials(user_id, "github", tokens)
    return start_session(store, user_id)


def start_session(store: AccountStore, user_id: UUID) -> str:
    token = secrets.token_urlsafe(32)
    store.create_session(hash_token(token), user_id, datetime.now(UTC) + SESSION_TTL)
    return token


def sign_in_as(store: AccountStore, email: str) -> str:
    user_id = store.user_id_by_email(email.lower())
    if user_id is None:
        raise AccessDenied("unknown_persona")
    return start_session(store, user_id)


def sign_out(store: AccountStore, token: str | None) -> None:
    if token:
        store.delete_session(hash_token(token))


def require_session(store: AccountStore, token: str | None) -> Session:
    session = store.find_session(hash_token(token)) if token else None
    if session is None:
        raise AccessDenied("not_signed_in")
    return session


def profile(store: AccountStore, token: str | None) -> Profile:
    session = require_session(store, token)
    return Profile(
        user_id=session.user_id,
        organization_id=session.organization_id,
        organizations=store.memberships(session.user_id),
        demo=False,
    )


def create_organization(store: AccountStore, token: str | None, name: str) -> UUID:
    return store.create_organization(name, require_session(store, token).user_id)


def select_organization(
    store: AccountStore, token: str | None, organization_id: UUID
) -> Membership:
    session = require_session(store, token)
    membership = next(
        (
            membership
            for membership in store.memberships(session.user_id)
            if membership.organization_id == organization_id
        ),
        None,
    )
    if membership is None:
        raise AccessDenied("not_a_member")
    store.set_session_organization(hash_token(token), organization_id)
    return membership


def current_context(store: AccountStore, token: str | None) -> Context:
    session = require_session(store, token)
    if session.organization_id is None or session.role is None:
        raise AccessDenied("no_organization_selected")
    return Context(
        user_id=session.user_id,
        github_user_id=session.github_user_id,
        organization_id=session.organization_id,
        role=session.role,
    )
