import json
import secrets
from collections.abc import AsyncIterator, Callable, Iterator
from contextlib import asynccontextmanager, contextmanager
from typing import Annotated
from uuid import UUID

from fastapi import Cookie, Depends, FastAPI, Header, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse, StreamingResponse
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from psycopg import Connection
from pydantic import BaseModel, Field

from ariadna import (
    accounts,
    actions,
    agent,
    audit_db,
    chat,
    credentials,
    drive_connector,
    github,
    github_connector,
    google,
    index_db,
    mcp_tokens,
    search,
    slack,
    telemetry,
    writes,
)
from ariadna.accounts import AccessDenied, AccountStore, Context, Membership, Profile
from ariadna.accounts_db import PostgresAccountStore
from ariadna.config import DEMO_MODE, DEMO_PERSONAS, MCP_URL, SECURE_COOKIES, WEB_URL
from ariadna.db import organization_scope, pool

SESSION_COOKIE = "ariadna_session"
STATE_COOKIE = "ariadna_oauth_state"
INSTALL_STATE_COOKIE = "ariadna_install_state"
GOOGLE_STATE_COOKIE = "ariadna_google_state"
SLACK_STATE_COOKIE = "ariadna_slack_state"
STATE_TTL_SECONDS = 600
STATUS_BY_REASON = {
    "not_signed_in": 401,
    "invalid_oauth_state": 400,
    "github_rejected_code": 400,
    "google_rejected_code": 400,
    "slack_rejected_code": 400,
    "drive_scope_missing": 403,
    "google_account_in_use": 409,
    "no_verified_email": 403,
    "not_a_member": 403,
    "not_allowed": 403,
    "installation_not_yours": 403,
    "invalid_signature": 401,
    "no_organization_selected": 409,
    "rate_limited": 429,
    "action_not_found": 404,
    "action_not_pending": 409,
    "unknown_persona": 404,
    "demo_read_only": 403,
}


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    pool.open()
    yield
    pool.close()


class Denied(BaseModel):
    detail: str


app = FastAPI(
    title="Ariadna",
    lifespan=lifespan,
    generate_unique_id_function=lambda route: route.name,
    responses={
        status: {"model": Denied} for status in sorted(set(STATUS_BY_REASON.values()))
    },
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[WEB_URL],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
if telemetry.start("ariadna-api"):
    FastAPIInstrumentor.instrument_app(
        app, excluded_urls="health", exclude_spans=["receive", "send"]
    )


@app.exception_handler(AccessDenied)
def access_denied(_: Request, error: AccessDenied) -> JSONResponse:
    return JSONResponse(
        {"detail": error.reason}, status_code=STATUS_BY_REASON[error.reason]
    )


def database() -> Iterator[Connection]:
    with pool.connection() as connection:
        yield connection


Database = Annotated[Connection, Depends(database, scope="function")]


def account_store(connection: Database) -> AccountStore:
    return PostgresAccountStore(connection)


Store = Annotated[AccountStore, Depends(account_store)]
SessionToken = Annotated[str | None, Cookie(alias=SESSION_COOKIE)]


def current_context(store: Store, token: SessionToken = None) -> Context:
    return accounts.current_context(store, token)


CurrentContext = Annotated[Context, Depends(current_context)]


def organization_database(
    context: CurrentContext, connection: Database
) -> Iterator[Connection]:
    with organization_scope(connection, context.organization_id):
        yield connection


OrganizationDatabase = Annotated[
    Connection, Depends(organization_database, scope="function")
]


def within_quota(context: CurrentContext, connection: OrganizationDatabase) -> Context:
    audit_db.check_quota(connection, context.user_id)
    return context


QuotaContext = Annotated[Context, Depends(within_quota)]


def set_cookie(response: Response, name: str, value: str, max_age: int) -> None:
    response.set_cookie(
        name,
        value,
        max_age=max_age,
        httponly=True,
        samesite="lax",
        secure=SECURE_COOKIES,
    )


def redirect_with_state(
    authorize: Callable[[str], str], cookie: str
) -> RedirectResponse:
    state = secrets.token_urlsafe(16)
    response = RedirectResponse(authorize(state))
    set_cookie(response, cookie, state, STATE_TTL_SECONDS)
    return response


def back_to_web(cookie: str) -> RedirectResponse:
    response = RedirectResponse(WEB_URL)
    response.delete_cookie(cookie)
    return response


def writable() -> None:
    if DEMO_MODE:
        raise AccessDenied("demo_read_only")


Writable = [Depends(writable)]


def check_state(state: str, expected: str | None) -> None:
    if expected is None or not secrets.compare_digest(state, expected):
        raise AccessDenied("invalid_oauth_state")


class OrganizationCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)


class OrganizationCreated(BaseModel):
    organization_id: UUID


class OrganizationSelection(BaseModel):
    organization_id: UUID


class DemoPersona(BaseModel):
    index: int
    name: str


class McpToken(BaseModel):
    token: str
    url: str
    expires_in_days: int


class ChatQuestion(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/auth/login")
def login() -> RedirectResponse:
    return redirect_with_state(github.authorize_url, STATE_COOKIE)


@app.get("/auth/callback")
def callback(
    code: str,
    state: str,
    store: Store,
    expected_state: Annotated[str | None, Cookie(alias=STATE_COOKIE)] = None,
) -> RedirectResponse:
    check_state(state, expected_state)
    user = github.fetch_user(code)
    token = accounts.sign_in(store, user.id, user.email, user.name, user.tokens)
    response = back_to_web(STATE_COOKIE)
    set_cookie(
        response, SESSION_COOKIE, token, int(accounts.SESSION_TTL.total_seconds())
    )
    return response


@app.post("/auth/logout", status_code=204)
def logout(store: Store, response: Response, token: SessionToken = None) -> None:
    accounts.sign_out(store, token)
    response.delete_cookie(SESSION_COOKIE)


@app.get("/auth/demo")
def demo_personas() -> list[DemoPersona]:
    return [
        DemoPersona(index=index, name=name)
        for index, (name, _) in enumerate(DEMO_PERSONAS)
    ]


@app.post("/auth/demo/{index}", status_code=204)
def sign_in_as_persona(index: int, store: Store, response: Response) -> None:
    if not 0 <= index < len(DEMO_PERSONAS):
        raise AccessDenied("unknown_persona")
    token = accounts.sign_in_as(store, DEMO_PERSONAS[index][1])
    set_cookie(
        response, SESSION_COOKIE, token, int(accounts.SESSION_TTL.total_seconds())
    )


@app.get("/me")
def me(store: Store, token: SessionToken = None) -> Profile:
    return accounts.profile(store, token).model_copy(update={"demo": DEMO_MODE})


@app.post("/organizations", status_code=201, dependencies=Writable)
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


@app.get("/connections/github/install", dependencies=Writable)
def install_github(context: CurrentContext) -> RedirectResponse:
    github_connector.require_manager(context)
    return redirect_with_state(github.install_url, INSTALL_STATE_COOKIE)


@app.get("/connections/github/setup")
def setup_github(
    installation_id: int,
    state: str,
    context: CurrentContext,
    connection: OrganizationDatabase,
    expected_state: Annotated[str | None, Cookie(alias=INSTALL_STATE_COOKIE)] = None,
) -> RedirectResponse:
    check_state(state, expected_state)
    github_connector.connect(connection, context, installation_id, state)
    return back_to_web(INSTALL_STATE_COOKIE)


@app.get("/connections/google/install", dependencies=Writable)
def install_google(context: CurrentContext) -> RedirectResponse:
    return redirect_with_state(google.authorize_url, GOOGLE_STATE_COOKIE)


@app.get("/connections/google/callback")
def google_callback(
    code: str,
    state: str,
    context: CurrentContext,
    connection: OrganizationDatabase,
    expected_state: Annotated[str | None, Cookie(alias=GOOGLE_STATE_COOKIE)] = None,
) -> RedirectResponse:
    check_state(state, expected_state)
    drive_connector.connect(connection, context, google.exchange_code(code), state)
    return back_to_web(GOOGLE_STATE_COOKIE)


@app.get("/connections/slack/install", dependencies=Writable)
def install_slack(context: CurrentContext) -> RedirectResponse:
    return redirect_with_state(slack.authorize_url, SLACK_STATE_COOKIE)


@app.get("/connections/slack/callback")
def slack_callback(
    code: str,
    state: str,
    context: CurrentContext,
    connection: OrganizationDatabase,
    expected_state: Annotated[str | None, Cookie(alias=SLACK_STATE_COOKIE)] = None,
) -> RedirectResponse:
    check_state(state, expected_state)
    credentials.save(connection, context.user_id, "slack", slack.exchange_code(code))
    return back_to_web(SLACK_STATE_COOKIE)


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


@app.post("/webhooks/google", status_code=202)
def google_webhook(
    connection: Database,
    channel_id: Annotated[UUID, Header(alias="X-Goog-Channel-ID")],
    state: Annotated[str, Header(alias="X-Goog-Resource-State")],
    message: Annotated[int, Header(alias="X-Goog-Message-Number")],
    token: Annotated[str | None, Header(alias="X-Goog-Channel-Token")] = None,
) -> dict[str, int]:
    return {
        "jobs": drive_connector.handle_notification(
            connection, channel_id, token, state, message
        )
    }


@app.get("/search")
def search_documents(
    q: Annotated[str, Query(min_length=1, max_length=1000)],
    context: QuotaContext,
    connection: OrganizationDatabase,
    k: Annotated[int, Query(ge=1, le=20)] = 5,
) -> list[search.Hit]:
    return search.audited_search(connection, context, q, k, "search")


@contextmanager
def scoped_connection(context: Context) -> Iterator[Connection]:
    with (
        pool.connection() as connection,
        organization_scope(connection, context.organization_id),
    ):
        yield connection


def agent_tools(
    context: Context,
) -> tuple[agent.Searcher, agent.Reader, agent.Proposer]:
    def search_more(query: str) -> list[search.Hit]:
        with scoped_connection(context) as connection:
            return search.audited_search(
                connection, context, query, chat.TOP_K, "agent_search"
            )

    def read(document_id: UUID) -> str | None:
        with scoped_connection(context) as connection:
            return index_db.document_content(
                connection, context.organization_id, context.user_id, document_id
            )

    def propose(tool: str, arguments: dict[str, object]) -> actions.Action:
        with scoped_connection(context) as connection:
            return actions.propose(connection, context, tool, arguments)

    return search_more, read, propose


@app.post(
    "/chat",
    response_model=None,
    responses={200: {"model": chat.ChatEvent, "content": {"text/event-stream": {}}}},
)
def ask(
    body: ChatQuestion, context: QuotaContext, connection: OrganizationDatabase
) -> StreamingResponse:
    hits = search.search(connection, context, body.question, chat.TOP_K)
    audit_db.record(
        connection,
        context.organization_id,
        context.user_id,
        "query",
        {
            "question": body.question,
            "chunk_ids": [str(hit.chunk_id) for hit in hits],
            "trace_id": telemetry.trace_id(),
        },
    )
    return StreamingResponse(
        chat.server_sent(
            agent.events(
                body.question,
                hits,
                *agent_tools(context),
                tools=agent.READ_TOOLS if DEMO_MODE else agent.TOOLS,
            )
        ),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.get("/actions")
def list_actions(
    context: CurrentContext, connection: OrganizationDatabase
) -> list[actions.Action]:
    return actions.mine(connection, context)


@app.post("/actions/{action_id}/approve", dependencies=Writable)
def approve_action(action_id: UUID, context: CurrentContext) -> actions.Action:
    return actions.approve(
        lambda: scoped_connection(context), context, action_id, writes.EXECUTORS
    )


@app.post("/actions/{action_id}/reject", dependencies=Writable)
def reject_action(
    action_id: UUID, context: CurrentContext, connection: OrganizationDatabase
) -> actions.Action:
    return actions.reject(connection, context, action_id)


@app.post("/mcp/tokens", status_code=201, dependencies=Writable)
def create_mcp_token(
    context: CurrentContext, connection: OrganizationDatabase
) -> McpToken:
    return McpToken(
        token=mcp_tokens.issue(connection, context),
        url=MCP_URL,
        expires_in_days=mcp_tokens.TOKEN_TTL.days,
    )
