import json
import secrets
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager
from typing import Annotated
from uuid import UUID

from fastapi import Cookie, Depends, FastAPI, Header, Query, Request, Response
from fastapi.responses import JSONResponse, RedirectResponse
from psycopg import Connection
from pydantic import BaseModel, Field

from ariadna import accounts, github, github_connector, search
from ariadna.accounts import AccessDenied, AccountStore, Context, Membership, Profile
from ariadna.accounts_db import PostgresAccountStore
from ariadna.config import SECURE_COOKIES, WEB_URL
from ariadna.db import pool

SESSION_COOKIE = "ariadna_session"
STATE_COOKIE = "ariadna_oauth_state"
INSTALL_STATE_COOKIE = "ariadna_install_state"
STATE_TTL_SECONDS = 600
STATUS_BY_REASON = {
    "not_signed_in": 401,
    "invalid_oauth_state": 400,
    "github_rejected_code": 400,
    "no_verified_email": 403,
    "not_a_member": 403,
    "not_allowed": 403,
    "installation_not_yours": 403,
    "invalid_signature": 401,
    "no_organization_selected": 409,
}


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    pool.open()
    yield
    pool.close()


app = FastAPI(title="Ariadna", lifespan=lifespan)


@app.exception_handler(AccessDenied)
def access_denied(_: Request, error: AccessDenied) -> JSONResponse:
    return JSONResponse(
        {"detail": error.reason}, status_code=STATUS_BY_REASON[error.reason]
    )


def database() -> Iterator[Connection]:
    with pool.connection() as connection:
        yield connection


Database = Annotated[Connection, Depends(database)]


def account_store(connection: Database) -> AccountStore:
    return PostgresAccountStore(connection)


Store = Annotated[AccountStore, Depends(account_store)]
SessionToken = Annotated[str | None, Cookie(alias=SESSION_COOKIE)]


def current_context(store: Store, token: SessionToken = None) -> Context:
    return accounts.current_context(store, token)


CurrentContext = Annotated[Context, Depends(current_context)]


def set_cookie(response: Response, name: str, value: str, max_age: int) -> None:
    response.set_cookie(
        name,
        value,
        max_age=max_age,
        httponly=True,
        samesite="lax",
        secure=SECURE_COOKIES,
    )


def check_state(state: str, expected: str | None) -> None:
    if expected is None or not secrets.compare_digest(state, expected):
        raise AccessDenied("invalid_oauth_state")


class OrganizationCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)


class OrganizationCreated(BaseModel):
    organization_id: UUID


class OrganizationSelection(BaseModel):
    organization_id: UUID


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/auth/login")
def login() -> RedirectResponse:
    state = secrets.token_urlsafe(16)
    response = RedirectResponse(github.authorize_url(state))
    set_cookie(response, STATE_COOKIE, state, STATE_TTL_SECONDS)
    return response


@app.get("/auth/callback")
def callback(
    code: str,
    state: str,
    store: Store,
    expected_state: Annotated[str | None, Cookie(alias=STATE_COOKIE)] = None,
) -> RedirectResponse:
    check_state(state, expected_state)
    user = github.fetch_user(code)
    token = accounts.sign_in(store, user.id, user.email, user.name)
    response = RedirectResponse(WEB_URL)
    response.delete_cookie(STATE_COOKIE)
    set_cookie(
        response, SESSION_COOKIE, token, int(accounts.SESSION_TTL.total_seconds())
    )
    return response


@app.post("/auth/logout", status_code=204)
def logout(store: Store, response: Response, token: SessionToken = None) -> None:
    accounts.sign_out(store, token)
    response.delete_cookie(SESSION_COOKIE)


@app.get("/me")
def me(store: Store, token: SessionToken = None) -> Profile:
    return accounts.profile(store, token)


@app.post("/organizations", status_code=201)
def create_organization(
    body: OrganizationCreate, store: Store, token: SessionToken = None
) -> OrganizationCreated:
    return OrganizationCreated(
        organization_id=accounts.create_organization(store, token, body.name)
    )


@app.put("/session/organization")
def select_organization(
    body: OrganizationSelection, store: Store, token: SessionToken = None
) -> Membership:
    return accounts.select_organization(store, token, body.organization_id)


@app.get("/organization")
def current_organization(context: CurrentContext) -> Context:
    return context


@app.get("/connections/github/install")
def install_github(context: CurrentContext) -> RedirectResponse:
    github_connector.require_manager(context)
    state = secrets.token_urlsafe(16)
    response = RedirectResponse(github.install_url(state))
    set_cookie(response, INSTALL_STATE_COOKIE, state, STATE_TTL_SECONDS)
    return response


@app.get("/connections/github/setup")
def setup_github(
    installation_id: int,
    state: str,
    context: CurrentContext,
    connection: Database,
    expected_state: Annotated[str | None, Cookie(alias=INSTALL_STATE_COOKIE)] = None,
) -> RedirectResponse:
    check_state(state, expected_state)
    github_connector.connect(connection, context, installation_id, state)
    response = RedirectResponse(WEB_URL)
    response.delete_cookie(INSTALL_STATE_COOKIE)
    return response


async def raw_body(request: Request) -> bytes:
    return await request.body()


@app.post("/webhooks/github", status_code=202)
def github_webhook(
    body: Annotated[bytes, Depends(raw_body)],
    connection: Database,
    event: Annotated[str, Header(alias="X-GitHub-Event")],
    delivery: Annotated[str, Header(alias="X-GitHub-Delivery")],
    signature: Annotated[str | None, Header(alias="X-Hub-Signature-256")] = None,
) -> dict[str, int]:
    github.verify_signature(body, signature)
    return {
        "jobs": github_connector.handle_webhook(
            connection, event, delivery, json.loads(body)
        )
    }


@app.get("/search")
def search_documents(
    q: Annotated[str, Query(min_length=1, max_length=1000)],
    context: CurrentContext,
    connection: Database,
    k: Annotated[int, Query(ge=1, le=20)] = 5,
) -> list[search.Hit]:
    return search.search(connection, context, q, k)
