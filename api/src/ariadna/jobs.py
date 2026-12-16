import logging
import threading
from collections.abc import Callable
from datetime import timedelta
from typing import Any, NamedTuple
from uuid import UUID

import psycopg
from psycopg import Connection
from psycopg.types.json import Jsonb

from ariadna import telemetry
from ariadna.config import DATABASE_URL

CHANNEL = "jobs"
RETRY_BASE_DELAY = timedelta(seconds=30)

logger = logging.getLogger(__name__)


class Job(NamedTuple):
    id: UUID
    organization_id: UUID
    kind: str
    payload: dict[str, Any]
    attempts: int
    max_attempts: int


Handler = Callable[[Connection, Job], None]
Scheduler = Callable[[Connection], float | None]
FINISHED_RETENTION = timedelta(days=7)
PURGE_INTERVAL_SECONDS = 3600


def enqueue(
    connection: Connection,
    organization_id: UUID,
    kind: str,
    payload: dict[str, Any],
    idempotency_key: str,
) -> bool:
    cursor = connection.execute(
        """
        INSERT INTO jobs (organization_id, kind, payload, idempotency_key)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT (organization_id, idempotency_key) DO NOTHING
        """,
        (organization_id, kind, Jsonb(payload), idempotency_key),
    )
    return cursor.rowcount == 1


def enqueue_unless_waiting(
    connection: Connection,
    organization_id: UUID,
    kind: str,
    payload: dict[str, Any],
    idempotency_key: str,
) -> bool:
    waiting = connection.execute(
        """
        SELECT 1 FROM jobs
        WHERE organization_id = %s AND kind = %s AND payload = %s
          AND status = 'queued'
        LIMIT 1 FOR UPDATE SKIP LOCKED
        """,
        (organization_id, kind, Jsonb(payload)),
    ).fetchone()
    return waiting is None and enqueue(
        connection, organization_id, kind, payload, idempotency_key
    )


def process_next(connection: Connection, handlers: dict[str, Handler]) -> bool:
    with connection.transaction():
        row = connection.execute(
            """
            SELECT id, organization_id, kind, payload, attempts, max_attempts
            FROM jobs
            WHERE status = 'queued' AND run_at <= now()
            ORDER BY run_at
            LIMIT 1
            FOR UPDATE SKIP LOCKED
            """
        ).fetchone()
        if row is None:
            return False
        job = Job(*row)
        handler = handlers.get(job.kind)
        if handler is None:
            record_failure(
                connection, job, f"unknown job kind {job.kind!r}", final=True
            )
            return True
        try:
            with (
                telemetry.stage(f"job.{job.kind}"),
                connection.transaction(),
            ):
                handler(connection, job)
        except Exception as error:
            record_failure(connection, job, repr(error), final=False)
        else:
            connection.execute(
                "UPDATE jobs SET status = 'done', attempts = attempts + 1,"
                " last_error = NULL WHERE id = %s",
                (job.id,),
            )
    return True


def record_failure(connection: Connection, job: Job, error: str, final: bool) -> None:
    attempts = job.attempts + 1
    if final or attempts >= job.max_attempts:
        connection.execute(
            "UPDATE jobs SET status = 'failed', attempts = %s, last_error = %s"
            " WHERE id = %s",
            (attempts, error, job.id),
        )
        logger.error("Job %s (%s) failed for good: %s", job.id, job.kind, error)
        return
    connection.execute(
        "UPDATE jobs SET attempts = %s, last_error = %s, run_at = now() + %s"
        " WHERE id = %s",
        (attempts, error, RETRY_BASE_DELAY * 2 ** (attempts - 1), job.id),
    )


def seconds_until_next_retry(connection: Connection) -> float | None:
    seconds = connection.execute(
        "SELECT extract(epoch FROM min(run_at) - now()) FROM jobs"
        " WHERE status = 'queued' AND run_at > now()"
    ).fetchone()[0]
    return None if seconds is None else float(seconds)


def purge_finished(connection: Connection) -> float:
    connection.execute(
        "DELETE FROM jobs WHERE status = 'done' AND updated_at < now() - %s",
        (FINISHED_RETENTION,),
    )
    return PURGE_INTERVAL_SECONDS


def run(handlers: dict[str, Handler], schedulers: list[Scheduler]) -> None:
    with (
        psycopg.connect(DATABASE_URL, autocommit=True) as listener,
        psycopg.connect(DATABASE_URL, autocommit=True) as connection,
    ):
        listener.execute(f"LISTEN {CHANNEL}")
        while True:
            while process_next(connection, handlers):
                pass
            deadlines = [
                seconds
                for seconds in (
                    seconds_until_next_retry(connection),
                    *(schedule(connection) for schedule in schedulers),
                )
                if seconds is not None
            ]
            timeout = min(deadlines, default=None)
            for _ in listener.notifies(timeout=timeout, stop_after=1):
                pass


def drain(handlers: dict[str, Handler]) -> None:
    with psycopg.connect(DATABASE_URL, autocommit=True) as connection:
        while process_next(connection, handlers):
            pass


if __name__ == "__main__":
    with psycopg.connect(DATABASE_URL, autocommit=True) as connection:
        organization_id = connection.execute(
            "INSERT INTO organizations (name) VALUES ('jobs smoke') RETURNING id"
        ).fetchone()[0]
        try:
            assert enqueue(connection, organization_id, "smoke", {}, "event-1")
            assert not enqueue(connection, organization_id, "smoke", {}, "event-1")

            with psycopg.connect(DATABASE_URL, autocommit=True) as listener:
                listener.execute(f"LISTEN {CHANNEL}")
                enqueue(connection, organization_id, "smoke", {}, "event-2")
                woken = list(listener.notifies(timeout=5, stop_after=1))
                assert woken, "no NOTIFY after enqueue"

            for number in range(3, 41):
                enqueue(connection, organization_id, "smoke", {}, f"event-{number}")
            processed: list[tuple[UUID, str]] = []
            lock = threading.Lock()

            def record(_: Connection, job: Job) -> None:
                with lock:
                    processed.append((job.id, threading.current_thread().name))
                threading.Event().wait(0.02)

            workers = [
                threading.Thread(target=drain, args=({"smoke": record},), name=name)
                for name in ("worker-a", "worker-b")
            ]
            for worker in workers:
                worker.start()
            for worker in workers:
                worker.join()
            ids = [job_id for job_id, _ in processed]
            assert len(ids) == len(set(ids)) == 40, len(ids)
            assert {name for _, name in processed} == {"worker-a", "worker-b"}

            def explode(_: Connection, job: Job) -> None:
                raise RuntimeError("boom")

            enqueue(connection, organization_id, "flaky", {}, "flaky-1")
            connection.execute(
                "UPDATE jobs SET max_attempts = 2 WHERE idempotency_key = 'flaky-1'"
            )
            drain({"flaky": explode})
            status, attempts = connection.execute(
                "SELECT status, attempts FROM jobs WHERE idempotency_key = 'flaky-1'"
            ).fetchone()
            assert (status, attempts) == ("queued", 1), (status, attempts)
            assert seconds_until_next_retry(connection) > 0
            connection.execute(
                "UPDATE jobs SET run_at = now() WHERE idempotency_key = 'flaky-1'"
            )
            drain({"flaky": explode})
            status, attempts = connection.execute(
                "SELECT status, attempts FROM jobs WHERE idempotency_key = 'flaky-1'"
            ).fetchone()
            assert (status, attempts) == ("failed", 2), (status, attempts)

            enqueue(connection, organization_id, "unknown", {}, "unknown-1")
            drain({})
            status = connection.execute(
                "SELECT status FROM jobs WHERE idempotency_key = 'unknown-1'"
            ).fetchone()[0]
            assert status == "failed", status

            payload = {"account": "a"}
            assert enqueue_unless_waiting(
                connection, organization_id, "sync", payload, "sync-1"
            )
            assert not enqueue_unless_waiting(
                connection, organization_id, "sync", payload, "sync-2"
            )
            with psycopg.connect(DATABASE_URL) as running, running.transaction():
                running.execute(
                    "SELECT 1 FROM jobs WHERE idempotency_key = 'sync-1' FOR UPDATE"
                )
                assert enqueue_unless_waiting(
                    connection, organization_id, "sync", payload, "sync-3"
                )
        finally:
            connection.execute(
                "DELETE FROM organizations WHERE id = %s", (organization_id,)
            )
    print("jobs smoke: ok")
