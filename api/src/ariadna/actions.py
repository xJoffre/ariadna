import hashlib
import json
from collections.abc import Callable, Mapping
from contextlib import AbstractContextManager
from datetime import datetime
from typing import Any, Literal
from uuid import UUID

import psycopg
from psycopg import Connection
from psycopg.rows import class_row
from psycopg.types.json import Jsonb
from pydantic import BaseModel

from ariadna import audit_db
from ariadna.accounts import AccessDenied, Context
from ariadna.config import DATABASE_URL

Status = Literal["pending", "approved", "rejected", "executed", "failed"]
Scoped = Callable[[], AbstractContextManager[Connection]]
Executor = Callable[[Scoped, Context, dict[str, Any]], dict[str, Any]]
COLUMNS = "id, tool, arguments, status, result, created_at, updated_at"


class Action(BaseModel, frozen=True):
    id: UUID
    tool: str
    arguments: dict[str, Any]
    status: Status
    result: dict[str, Any] | None
    created_at: datetime
    updated_at: datetime


def idempotency_key(context: Context, tool: str, arguments: dict[str, Any]) -> str:
    payload = json.dumps(
        [str(context.user_id), tool, arguments], sort_keys=True, ensure_ascii=False
    )
    return hashlib.sha256(payload.encode()).hexdigest()


def record(
    connection: Connection, context: Context, event: str, action: Action
) -> None:
    audit_db.record(
        connection,
        context.organization_id,
        context.user_id,
        event,
        {"action_id": str(action.id), "tool": action.tool, "result": action.result},
    )


def propose(
    connection: Connection, context: Context, tool: str, arguments: dict[str, Any]
) -> Action:
    key = idempotency_key(context, tool, arguments)
    cursor = connection.cursor(row_factory=class_row(Action))
    action = cursor.execute(
        "INSERT INTO agent_actions"
        " (organization_id, user_id, tool, arguments, idempotency_key)"
        " VALUES (%s, %s, %s, %s, %s)"
        " ON CONFLICT (organization_id, idempotency_key) DO NOTHING"
        f" RETURNING {COLUMNS}",
        (context.organization_id, context.user_id, tool, Jsonb(arguments), key),
    ).fetchone()
    if action is not None:
        record(connection, context, "action_proposed", action)
        return action
    return cursor.execute(
        f"SELECT {COLUMNS} FROM agent_actions"
        " WHERE organization_id = %s AND idempotency_key = %s",
        (context.organization_id, key),
    ).fetchone()


def mine(connection: Connection, context: Context) -> list[Action]:
    return (
        connection.cursor(row_factory=class_row(Action))
        .execute(
            f"SELECT {COLUMNS} FROM agent_actions WHERE user_id = %s"
            " ORDER BY created_at DESC LIMIT 50",
            (context.user_id,),
        )
        .fetchall()
    )


def transition(
    connection: Connection,
    context: Context,
    action_id: UUID,
    source: Status,
    target: Status,
    result: dict[str, Any] | None = None,
) -> Action:
    cursor = connection.cursor(row_factory=class_row(Action))
    action = cursor.execute(
        "UPDATE agent_actions SET status = %s, result = %s"
        " WHERE id = %s AND user_id = %s AND status = %s"
        f" RETURNING {COLUMNS}",
        (target, Jsonb(result) if result else None, action_id, context.user_id, source),
    ).fetchone()
    if action is not None:
        record(connection, context, f"action_{target}", action)
        return action
    exists = connection.execute(
        "SELECT 1 FROM agent_actions WHERE id = %s AND user_id = %s",
        (action_id, context.user_id),
    ).fetchone()
    raise AccessDenied("action_not_pending" if exists else "action_not_found")


def reject(connection: Connection, context: Context, action_id: UUID) -> Action:
    return transition(connection, context, action_id, "pending", "rejected")


def approve(
    scoped: Scoped,
    context: Context,
    action_id: UUID,
    executors: Mapping[str, Executor],
) -> Action:
    with scoped() as connection:
        action = transition(connection, context, action_id, "pending", "approved")
    try:
        executor = executors[action.tool]
        result, target = executor(scoped, context, action.arguments), "executed"
    except Exception as error:
        result, target = {"error": f"{type(error).__name__}: {error}"}, "failed"
    with scoped() as connection:
        return transition(connection, context, action.id, "approved", target, result)


if __name__ == "__main__":
    from contextlib import contextmanager

    from ariadna.db import organization_scope

    with psycopg.connect(DATABASE_URL) as setup:
        organization_id = setup.execute(
            "INSERT INTO organizations (name) VALUES ('actions smoke') RETURNING id"
        ).fetchone()[0]
        user_id, other_id = (
            setup.execute(
                "INSERT INTO users (email, name, github_user_id)"
                " VALUES (%s, 'Actions', %s) RETURNING id",
                (f"actions{number}@teselia.example", -330 - number),
            ).fetchone()[0]
            for number in (1, 2)
        )
        setup.commit()
    context = Context(
        user_id=user_id,
        github_user_id=None,
        organization_id=organization_id,
        role="member",
    )
    other = context.model_copy(update={"user_id": other_id})

    @contextmanager
    def scoped():
        with (
            psycopg.connect(DATABASE_URL) as connection,
            organization_scope(connection, organization_id),
        ):
            yield connection

    calls: list[dict[str, Any]] = []

    def create(_: Scoped, __: Context, arguments: dict[str, Any]) -> dict[str, Any]:
        calls.append(arguments)
        return {"url": "https://example.test/1"}

    executors = {"create_thing": create}
    try:
        with scoped() as connection:
            first = propose(connection, context, "create_thing", {"title": "A"})
            again = propose(connection, context, "create_thing", {"title": "A"})
            assert first.id == again.id and first.status == "pending"
        assert calls == [], "a proposal must not run anything"
        try:
            approve(scoped, other, first.id, executors)
            raise AssertionError("approved someone else's action")
        except AccessDenied as error:
            assert error.reason == "action_not_found"
        done = approve(scoped, context, first.id, executors)
        assert done.status == "executed" and done.result == {
            "url": "https://example.test/1"
        }
        try:
            approve(scoped, context, first.id, executors)
            raise AssertionError("approved twice")
        except AccessDenied as error:
            assert error.reason == "action_not_pending"
        assert calls == [{"title": "A"}], calls
        with scoped() as connection:
            second = propose(connection, context, "unknown_tool", {})
        failed = approve(scoped, context, second.id, executors)
        assert failed.status == "failed" and "KeyError" in failed.result["error"]
        with scoped() as connection:
            third = propose(connection, context, "create_thing", {"title": "B"})
            assert reject(connection, context, third.id).status == "rejected"
            assert [action.status for action in mine(connection, context)] == [
                "rejected",
                "failed",
                "executed",
            ]
            events = connection.execute(
                "SELECT event FROM audit_log WHERE user_id = %s ORDER BY id",
                (user_id,),
            ).fetchall()
            assert [event for (event,) in events] == [
                "action_proposed",
                "action_approved",
                "action_executed",
                "action_proposed",
                "action_approved",
                "action_failed",
                "action_proposed",
                "action_rejected",
            ], events
    finally:
        with psycopg.connect(DATABASE_URL) as cleanup:
            cleanup.execute(
                "DELETE FROM organizations WHERE id = %s", (organization_id,)
            )
            cleanup.execute(
                "DELETE FROM users WHERE id IN (%s, %s)", (user_id, other_id)
            )
    print("actions smoke: ok")
