import base64
from collections.abc import Iterator
from datetime import datetime
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx
from psycopg import Connection

from ariadna import github, index_db, indexing, jobs
from ariadna.accounts import AccessDenied, Context
from ariadna.index_db import Document, Grantee
from ariadna.jobs import Job

SOURCE = "github"
MANAGER_ROLES = {"owner", "admin"}
MARKDOWN_SUFFIX = ".md"
PUBLIC = Grantee("public", "public", "public")
SYNC_INSTALLATION = "github_sync_installation"
SYNC_REPOSITORY = "github_sync_repository"
SYNC_ACCESS = "github_sync_access"
REPOSITORY_EVENTS = {"issues"}
ACCESS_EVENTS = {"member", "membership", "team", "organization", "repository"}
INSTALLATION_EVENTS = {
    "installation_repositories",
    "membership",
    "organization",
    "team",
}
LOSS_OF_ACCESS = {"deleted", "suspend"}


def require_manager(context: Context) -> None:
    if context.role not in MANAGER_ROLES:
        raise AccessDenied("not_allowed")


def connect(
    connection: Connection, context: Context, installation_id: int, setup_key: str
) -> UUID:
    require_manager(context)
    if context.github_user_id is None or not owns_installation(
        installation_id, context.github_user_id
    ):
        raise AccessDenied("installation_not_yours")
    connection_id = index_db.upsert_connection(
        connection,
        context.organization_id,
        SOURCE,
        str(installation_id),
        index_db.RECONCILE_INTERVAL,
    )
    jobs.enqueue(
        connection,
        context.organization_id,
        SYNC_INSTALLATION,
        {"connection_id": str(connection_id)},
        f"github:setup:{setup_key}",
    )
    return connection_id


def owns_installation(installation_id: int, github_user_id: int) -> bool:
    account = github.installation_account(installation_id)
    if account["type"] == "User":
        return account["id"] == github_user_id
    return github.is_organization_admin(
        installation_id, account["login"], github_user_id
    )


def handle_webhook(
    connection: Connection, event: str, delivery: str, payload: dict[str, Any]
) -> int:
    if "installation" not in payload:
        return 0
    targets = index_db.active_connections(
        connection, SOURCE, str(payload["installation"]["id"])
    )
    if event == "installation" and payload["action"] in LOSS_OF_ACCESS:
        for _, connection_id in targets:
            index_db.revoke_connection(connection, connection_id)
        return len(targets)
    work = webhook_job(event, payload)
    if work is None:
        return 0
    kind, arguments = work
    for organization_id, connection_id in targets:
        jobs.enqueue(
            connection,
            organization_id,
            kind,
            {"connection_id": str(connection_id), **arguments},
            f"github:{delivery}",
        )
    return len(targets)


def webhook_job(
    event: str, payload: dict[str, Any]
) -> tuple[str, dict[str, Any]] | None:
    if event == "push":
        repository = payload["repository"]
        if payload["ref"] != f"refs/heads/{repository['default_branch']}":
            return None
        return SYNC_REPOSITORY, {"repository_id": repository["id"]}
    if event in REPOSITORY_EVENTS:
        return SYNC_REPOSITORY, {"repository_id": payload["repository"]["id"]}
    if event in ACCESS_EVENTS:
        repository = payload.get("repository")
        return SYNC_ACCESS, {"repository_id": repository["id"]} if repository else {}
    if event in INSTALLATION_EVENTS:
        return SYNC_INSTALLATION, {}
    return None


def schedule_reconciliations(connection: Connection) -> float | None:
    index_db.queue_due_reconciliations(
        connection, SOURCE, SYNC_INSTALLATION, index_db.RECONCILE_INTERVAL
    )
    return index_db.seconds_until_next_reconciliation(connection, SOURCE)


def sync_installation(connection: Connection, job: Job) -> None:
    connection_id = UUID(job.payload["connection_id"])
    installation_id = index_db.connection_external_id(
        connection, job.organization_id, connection_id
    )
    with github.installation_client(installation_id) as client:
        repositories = list(
            github.paginate(client, "/installation/repositories", "repositories")
        )
    index_db.delete_documents_outside(
        connection,
        connection_id,
        [f"{repository['id']}:" for repository in repositories],
    )
    for repository in repositories:
        jobs.enqueue(
            connection,
            job.organization_id,
            SYNC_REPOSITORY,
            {
                "connection_id": job.payload["connection_id"],
                "repository_id": repository["id"],
            },
            f"{job.id}:{repository['id']}",
        )


def sync_repository(connection: Connection, job: Job) -> None:
    connection_id = UUID(job.payload["connection_id"])
    installation_id = index_db.connection_external_id(
        connection, job.organization_id, connection_id
    )
    with github.installation_client(installation_id) as client:
        repository = (
            client.get(f"/repositories/{job.payload['repository_id']}")
            .raise_for_status()
            .json()
        )
        documents = list(repository_documents(client, repository))
        grantees = repository_grantees(client, repository)
    prefix = f"{repository['id']}:"
    index_db.replace_documents(
        connection, job.organization_id, connection_id, prefix, documents
    )
    index_db.replace_access(
        connection, job.organization_id, connection_id, prefix, grantees
    )
    indexing.index_pending(connection, connection_id)


def sync_access(connection: Connection, job: Job) -> None:
    connection_id = UUID(job.payload["connection_id"])
    installation_id = index_db.connection_external_id(
        connection, job.organization_id, connection_id
    )
    with github.installation_client(installation_id) as client:
        if "repository_id" in job.payload:
            repositories = [
                client.get(f"/repositories/{job.payload['repository_id']}")
                .raise_for_status()
                .json()
            ]
        else:
            repositories = list(
                github.paginate(client, "/installation/repositories", "repositories")
            )
        for repository in repositories:
            index_db.replace_access(
                connection,
                job.organization_id,
                connection_id,
                f"{repository['id']}:",
                repository_grantees(client, repository),
            )


def repository_documents(
    client: httpx.Client, repository: dict[str, Any]
) -> Iterator[Document]:
    name = repository["full_name"]
    branch = repository["default_branch"]
    head = client.get(f"/repos/{name}/commits/{branch}")
    if head.status_code != httpx.codes.CONFLICT:
        committed_at = datetime.fromisoformat(
            head.raise_for_status().json()["commit"]["committer"]["date"]
        )
        tree = (
            client.get(f"/repos/{name}/git/trees/{branch}", params={"recursive": 1})
            .raise_for_status()
            .json()
        )
        if tree["truncated"]:
            raise RuntimeError(f"the file tree of {name} is too large to list")
        for entry in tree["tree"]:
            if entry["type"] == "blob" and entry["path"].lower().endswith(
                MARKDOWN_SUFFIX
            ):
                blob = (
                    client.get(f"/repos/{name}/git/blobs/{entry['sha']}")
                    .raise_for_status()
                    .json()
                )
                content = base64.b64decode(blob["content"]).decode(errors="replace")
                yield Document(
                    f"{repository['id']}:file:{entry['path']}",
                    markdown_title(content, entry["path"]),
                    f"{repository['html_url']}/blob/{quote(branch)}/{quote(entry['path'])}",
                    content,
                    committed_at,
                )
    if repository["has_issues"]:
        for issue in github.paginate(
            client, f"/repos/{name}/issues", params={"state": "all"}
        ):
            if "pull_request" not in issue:
                yield Document(
                    f"{repository['id']}:issue:{issue['number']}",
                    f"{name}#{issue['number']} {issue['title']}",
                    issue["html_url"],
                    f"# {issue['title']}\n\n{issue['body'] or ''}",
                    datetime.fromisoformat(issue["updated_at"]),
                )


def repository_grantees(
    client: httpx.Client, repository: dict[str, Any]
) -> list[Grantee]:
    if not repository["private"]:
        return [PUBLIC]
    return [
        Grantee("user", str(user["id"]), user["login"])
        for user in github.paginate(
            client,
            f"/repos/{repository['full_name']}/collaborators",
            params={"affiliation": "all"},
        )
    ]


def markdown_title(content: str, path: str) -> str:
    return next(
        (line[2:].strip() for line in content.splitlines() if line.startswith("# ")),
        path,
    )
