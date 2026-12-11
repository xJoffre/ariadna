from typing import Any
from uuid import UUID

from psycopg import Connection
from psycopg.types.json import Jsonb


def record(
    connection: Connection,
    organization_id: UUID,
    user_id: UUID,
    event: str,
    details: dict[str, Any],
) -> None:
    connection.execute(
        "INSERT INTO audit_log (organization_id, user_id, event, details)"
        " VALUES (%s, %s, %s, %s)",
        (organization_id, user_id, event, Jsonb(details)),
    )
