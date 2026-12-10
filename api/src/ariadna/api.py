import secrets
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager
from typing import Annotated
from uuid import UUID

from fastapi import Cookie, Depends, FastAPI, Request, Response
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import BaseModel, Field

from ariadna import accounts, github
from ariadna.accounts import AccessDenied, AccountStore, Context, Membership, Profile
from ariadna.accounts_db import PostgresAccountStore
from ariadna.config import SECURE_COOKIES, WEB_URL
from ariadna.db import pool

SESSION_COOKIE = "ariadna_session"
STATE_COOKIE = "ariadna_oauth_state"
STATE_TTL_SECONDS = 600
STATUS_BY_REASON = {
    "not_signed_in": 401,
    "invalid_oauth_state": 400,
    "github_rejected_code": 400,
    "no_verified_email": 403,
    "not_a_member": 403,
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


def account_store() -> Iterator[AccountStore]:
    with pool.connection() as connection:
        yield PostgresAccountStore(connection)


Store = Annotated[AccountStore, Depends(account_store)]
SessionToken = Annotated[str | None, Cookie(alias=SESSION_COOKIE)]


def current_context(store: Store, token: SessionToken = None) -> Context:
    return accounts.current_context(store, token)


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
    response.set_cookie(
        STATE_COOKIE,
        state,
        max_age=STATE_TTL_SECONDS,
        httponly=True,
        samesite="lax",
        secure=SECURE_COOKIES,
    )
    return response


@app.get("/auth/callback")
def callback(
    code: str,
    state: str,
    store: Store,
    expected_state: Annotated[str | None, Cookie(alias=STATE_COOKIE)] = None,
) -> RedirectResponse:
    if expected_state is None or not secrets.compare_digest(state, expected_state):
        raise AccessDenied("invalid_oauth_state")
    user = github.fetch_user(code)
    token = accounts.sign_in(store, user.id, user.email, user.name)
    response = RedirectResponse(WEB_URL)
    response.delete_cookie(STATE_COOKIE)
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=int(accounts.SESSION_TTL.total_seconds()),
        httponly=True,
        samesite="lax",
        secure=SECURE_COOKIES,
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
def current_organization(
    context: Annotated[Context, Depends(current_context)],
) -> Context:
    return context
