import base64
import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
import tomllib
import webbrowser
from functools import cache
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

import httpx
import psycopg

from ariadna import github, google
from ariadna.accounts_db import (
    PostgresAccountStore,
    add_member,
    ensure_github_user,
    owned_organization,
)
from ariadna.config import DATABASE_URL, DEMO_DIR

CORPUS = DEMO_DIR / "teselia"
RIVAL = DEMO_DIR / "rival"
IDENTITIES = DEMO_DIR / "identities.toml"
FRONT_MATTER = "+++"
LOADER_PORT = 8765
LOADER_REDIRECT_URI = f"http://localhost:{LOADER_PORT}/"
DRIVE_FILE_SCOPE = "https://www.googleapis.com/auth/drive.file"
UPLOAD_URL = "https://www.googleapis.com/upload/drive/v3/files"
FOLDER = "application/vnd.google-apps.folder"
DRIVE_FOLDER_NAME = "Teselia (demo)"
GITHUB_WRITE_PAUSE_SECONDS = 1
GITHUB_TIMEOUT_SECONDS = 60
DELETE_ISSUE = (
    "mutation($id: ID!) { deleteIssue(input: {issueId: $id}) { clientMutationId } }"
)
STEPS = ("github", "drive", "ariadna")


def read_markdown(path: Path) -> tuple[dict[str, Any], str]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith(FRONT_MATTER + "\n"):
        return {}, text
    header, body = text.removeprefix(FRONT_MATTER + "\n").split(
        f"\n{FRONT_MATTER}\n", 1
    )
    return tomllib.loads(header), body.lstrip("\n")


@cache
def corpus_settings(name: str) -> dict[str, Any]:
    return tomllib.loads((CORPUS / name).read_text(encoding="utf-8"))


def people() -> dict[str, Any]:
    return corpus_settings("people.toml")


def repositories() -> dict[str, Any]:
    return corpus_settings("repos.toml")


def can_read(person: str, path: str) -> bool:
    team = people()[person]["team"]
    area, name, *_ = path.split("/")
    if area == RIVAL.name:
        return False
    if area in {"github", "issues"}:
        repository = repositories()[name]
        return not repository["private"] or team in repository["teams"]
    meta, _ = read_markdown(CORPUS / path)
    return bool({person, team} & set(meta["access"]))


def drive_grantee(key: str, identities: dict[str, Any]) -> dict[str, str]:
    if key in identities["teams"]:
        return {
            "type": "group",
            "emailAddress": identities["teams"][key]["google_group"],
        }
    if key in identities["people"]:
        return {"type": "user", "emailAddress": identities["people"][key]["google"]}
    raise KeyError(f"unknown access key {key!r}")


def github_token() -> str:
    return subprocess.run(
        ["gh", "auth", "token"], capture_output=True, text=True, check=True
    ).stdout.strip()


def load_github(identities: dict[str, Any]) -> None:
    organization = identities["github_organization"]
    token = github_token()
    with github.api_client(token) as client:
        client.timeout = httpx.Timeout(GITHUB_TIMEOUT_SECONDS)
        client.get(f"/orgs/{organization}").raise_for_status()
        client.patch(
            f"/orgs/{organization}", json={"default_repository_permission": "none"}
        ).raise_for_status()
        for team in identities["teams"]:
            response = client.post(
                f"/orgs/{organization}/teams", json={"name": team, "privacy": "closed"}
            )
            if response.status_code != httpx.codes.UNPROCESSABLE_ENTITY:
                response.raise_for_status()
        for key, person in identities["people"].items():
            client.put(
                f"/orgs/{organization}/teams/{people()[key]['team']}"
                f"/memberships/{person['github']}",
                json={"role": "member"},
            ).raise_for_status()
        for name, spec in repositories().items():
            reset_repository(client, token, organization, name, spec)
            for team in spec["teams"]:
                client.put(
                    f"/orgs/{organization}/teams/{team}/repos/{organization}/{name}",
                    json={"permission": "push"},
                ).raise_for_status()
            load_issues(client, organization, name)
            print(f"github: {organization}/{name}")


def reset_repository(
    client: httpx.Client, token: str, organization: str, name: str, spec: dict[str, Any]
) -> None:
    settings = {"description": spec["description"], "private": spec["private"]}
    response = client.post(
        f"/orgs/{organization}/repos", json={"name": name, **settings}
    )
    if response.status_code == httpx.codes.UNPROCESSABLE_ENTITY:
        client.patch(f"/repos/{organization}/{name}", json=settings).raise_for_status()
    else:
        response.raise_for_status()
    push_files(token, organization, name)
    issues = list(
        github.paginate(
            client, f"/repos/{organization}/{name}/issues", params={"state": "all"}
        )
    )
    for issue in issues:
        result = (
            client.post(
                "/graphql",
                json={"query": DELETE_ISSUE, "variables": {"id": issue["node_id"]}},
            )
            .raise_for_status()
            .json()
        )
        if result.get("errors"):
            raise RuntimeError(result["errors"])


def push_files(token: str, organization: str, name: str) -> None:
    credentials = base64.b64encode(f"x-access-token:{token}".encode()).decode()
    environment = {
        **os.environ,
        "GIT_CONFIG_COUNT": "1",
        "GIT_CONFIG_KEY_0": "http.extraHeader",
        "GIT_CONFIG_VALUE_0": f"Authorization: Basic {credentials}",
    }
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        shutil.copytree(CORPUS / "github" / name, folder, dirs_exist_ok=True)

        def git(*arguments: str) -> None:
            subprocess.run(
                ["git", *arguments],
                cwd=folder,
                env=environment,
                check=True,
                capture_output=True,
            )

        git("init", "-b", "main")
        git("add", ".")
        git(
            "-c",
            "user.name=Teselia",
            "-c",
            "user.email=demo@teselia.example",
            "commit",
            "-m",
            "Contenido de la demo",
        )
        git("push", "--force", f"https://github.com/{organization}/{name}.git", "main")


def load_issues(client: httpx.Client, organization: str, name: str) -> None:
    for path in sorted((CORPUS / "issues" / name).glob("*.md")):
        meta, body = read_markdown(path)
        issue = (
            client.post(
                f"/repos/{organization}/{name}/issues",
                json={
                    "title": meta["title"],
                    "body": body,
                    "labels": meta.get("labels", []),
                },
            )
            .raise_for_status()
            .json()
        )
        if meta.get("state") == "closed":
            client.patch(
                f"/repos/{organization}/{name}/issues/{issue['number']}",
                json={"state": "closed"},
            ).raise_for_status()
        time.sleep(GITHUB_WRITE_PAUSE_SECONDS)


def owner_drive(identities: dict[str, Any]) -> httpx.Client:
    state = secrets.token_urlsafe(16)
    url = google.authorize_url(state, LOADER_REDIRECT_URI, DRIVE_FILE_SCOPE)
    print(f"drive: autoriza con {identities['google_owner']} en el navegador\n{url}")
    webbrowser.open(url)
    grant = google.grant_code(wait_for_code(state), LOADER_REDIRECT_URI)
    if "access_token" not in grant:
        sys.exit(f"Google rechazó el código: {grant.get('error')}")
    return google.drive_session(grant["access_token"])


def wait_for_code(state: str) -> str:
    received: dict[str, list[str]] = {}

    class Callback(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            received.update(parse_qs(urlparse(self.path).query))
            self.send_response(httpx.codes.OK)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"Listo, vuelve a la terminal.")

        def log_message(self, *_: Any) -> None:
            return

    with HTTPServer(("localhost", LOADER_PORT), Callback) as server:
        while "code" not in received and "error" not in received:
            server.handle_request()
    if received.get("state") != [state] or "code" not in received:
        sys.exit(f"Google no autorizó la carga: {received.get('error')}")
    return received["code"][0]


def load_drive(identities: dict[str, Any]) -> None:
    with owner_drive(identities) as client:
        existing = (
            client.get(
                "/files",
                params={
                    "q": f"name = '{DRIVE_FOLDER_NAME}' and mimeType = '{FOLDER}' and trashed = false",
                    "fields": "files(id)",
                },
            )
            .raise_for_status()
            .json()["files"]
        )
        for folder in existing:
            client.delete(f"/files/{folder['id']}").raise_for_status()
        folder_id = (
            client.post("/files", json={"name": DRIVE_FOLDER_NAME, "mimeType": FOLDER})
            .raise_for_status()
            .json()["id"]
        )
        for path in sorted((CORPUS / "drive").rglob("*.md")):
            meta, body = read_markdown(path)
            file_id = create_document(client, folder_id, meta, body)
            for key in meta["access"]:
                client.post(
                    f"/files/{file_id}/permissions",
                    params={"sendNotificationEmail": False},
                    json={"role": "reader", **drive_grantee(key, identities)},
                ).raise_for_status()
            print(f"drive: {meta['title']}")


def create_document(
    client: httpx.Client, folder_id: str, meta: dict[str, Any], body: str
) -> str:
    document_id = upload(
        client,
        {"name": meta["title"], "mimeType": google.GOOGLE_DOC, "parents": [folder_id]},
        body.encode(),
        "text/markdown",
    )
    if meta.get("format") != "pdf":
        return document_id
    pdf = (
        client.get(f"/files/{document_id}/export", params={"mimeType": google.PDF})
        .raise_for_status()
        .content
    )
    client.delete(f"/files/{document_id}").raise_for_status()
    return upload(
        client,
        {"name": f"{meta['title']}.pdf", "parents": [folder_id]},
        pdf,
        google.PDF,
    )


def upload(
    client: httpx.Client, metadata: dict[str, Any], content: bytes, content_type: str
) -> str:
    boundary = secrets.token_hex(16)
    body = (
        (
            f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n"
            f"{json.dumps(metadata)}\r\n--{boundary}\r\nContent-Type: {content_type}\r\n\r\n"
        ).encode()
        + content
        + f"\r\n--{boundary}--".encode()
    )
    return (
        client.post(
            UPLOAD_URL,
            params={"uploadType": "multipart"},
            content=body,
            headers={"Content-Type": f"multipart/related; boundary={boundary}"},
        )
        .raise_for_status()
        .json()["id"]
    )


def load_ariadna(identities: dict[str, Any]) -> None:
    with (
        github.api_client(github_token()) as client,
        psycopg.connect(DATABASE_URL) as connection,
    ):
        roles = {}
        for key, person in identities["people"].items():
            user = client.get(f"/users/{person['github']}").raise_for_status().json()
            user_id = ensure_github_user(
                connection, user["id"], user["login"], user.get("name") or user["login"]
            )
            roles[user_id] = people()[key]["role"]
        owner = next(user_id for user_id, role in roles.items() if role == "owner")
        name = identities["ariadna_organization"]
        organization_id = owned_organization(
            connection, name, owner
        ) or PostgresAccountStore(connection).create_organization(name, owner)
        for user_id, role in roles.items():
            add_member(connection, organization_id, user_id, role)
    print(f"ariadna: {name} con {len(roles)} miembros")


if __name__ == "__main__":
    steps = sys.argv[1:] or list(STEPS)
    if unknown := set(steps) - set(STEPS):
        sys.exit(f"Pasos desconocidos: {', '.join(unknown)}. Usa: {' '.join(STEPS)}")
    identities = tomllib.loads(IDENTITIES.read_text(encoding="utf-8"))
    loaders = {"github": load_github, "drive": load_drive, "ariadna": load_ariadna}
    for step in steps:
        loaders[step](identities)
