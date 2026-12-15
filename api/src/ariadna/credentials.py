import json
from typing import Any
from uuid import UUID

from cryptography.fernet import Fernet
from psycopg import Connection

from ariadna.config import CREDENTIALS_KEY

BOX = Fernet(CREDENTIALS_KEY)


def seal(secret: str) -> bytes:
    return BOX.encrypt(secret.encode())


def unseal(sealed: bytes) -> str:
    return BOX.decrypt(sealed).decode()


def save(
    connection: Connection, user_id: UUID, provider: str, tokens: dict[str, Any]
) -> None:
    connection.execute(
        "INSERT INTO user_credentials (user_id, provider, sealed) VALUES (%s, %s, %s)"
        " ON CONFLICT (user_id, provider) DO UPDATE SET sealed = EXCLUDED.sealed",
        (user_id, provider, seal(json.dumps(tokens))),
    )


def load(connection: Connection, user_id: UUID, provider: str) -> dict[str, Any] | None:
    row = connection.execute(
        "SELECT sealed FROM user_credentials WHERE user_id = %s AND provider = %s",
        (user_id, provider),
    ).fetchone()
    return json.loads(unseal(row[0])) if row else None
