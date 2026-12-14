import logging
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from io import BytesIO
from typing import Any, NamedTuple
from urllib.parse import urlencode
from uuid import UUID

import httpx
from pypdf import PdfReader
from pypdf.errors import PyPdfError

from ariadna.accounts import AccessDenied
from ariadna.config import (
    GOOGLE_CLIENT_ID,
    GOOGLE_CLIENT_SECRET,
    GOOGLE_REDIRECT_URI,
    GOOGLE_WEBHOOK_URL,
)

AUTHORIZE_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"
DRIVE_URL = "https://www.googleapis.com/drive/v3"
DRIVE_SCOPE = "https://www.googleapis.com/auth/drive.readonly"
GOOGLE_DOC = "application/vnd.google-apps.document"
PDF = "application/pdf"
FILES_QUERY = f"trashed = false and (mimeType = '{GOOGLE_DOC}' or mimeType = '{PDF}')"
FILE_FIELDS = "nextPageToken, files(id, name, mimeType, modifiedTime, webViewLink)"
PAGE_SIZE = 100
TIMEOUT_SECONDS = 60
CHANNEL_TTL = timedelta(days=6)

logging.getLogger("pypdf").setLevel(logging.ERROR)


class GoogleAccount(NamedTuple):
    email: str
    refresh_token: str


class Channel(NamedTuple):
    resource_id: str
    expires_at: datetime


def authorize_url(
    state: str,
    redirect_uri: str = GOOGLE_REDIRECT_URI,
    scope: str = f"openid email {DRIVE_SCOPE}",
) -> str:
    return f"{AUTHORIZE_URL}?" + urlencode(
        {
            "client_id": GOOGLE_CLIENT_ID,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": scope,
            "access_type": "offline",
            "prompt": "select_account consent",
            "include_granted_scopes": "true",
            "state": state,
        }
    )


def grant_code(code: str, redirect_uri: str = GOOGLE_REDIRECT_URI) -> dict[str, Any]:
    return httpx.post(
        TOKEN_URL,
        data={
            "code": code,
            "client_id": GOOGLE_CLIENT_ID,
            "client_secret": GOOGLE_CLIENT_SECRET,
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code",
        },
    ).json()


def exchange_code(code: str) -> GoogleAccount:
    grant = grant_code(code)
    if "refresh_token" not in grant:
        raise AccessDenied("google_rejected_code")
    if DRIVE_SCOPE not in grant.get("scope", "").split():
        raise AccessDenied("drive_scope_missing")
    profile = (
        httpx.get(
            USERINFO_URL, headers={"Authorization": f"Bearer {grant['access_token']}"}
        )
        .raise_for_status()
        .json()
    )
    if not profile.get("email_verified"):
        raise AccessDenied("no_verified_email")
    return GoogleAccount(profile["email"].lower(), grant["refresh_token"])


def drive_client(refresh_token: str) -> httpx.Client:
    grant = (
        httpx.post(
            TOKEN_URL,
            data={
                "client_id": GOOGLE_CLIENT_ID,
                "client_secret": GOOGLE_CLIENT_SECRET,
                "refresh_token": refresh_token,
                "grant_type": "refresh_token",
            },
        )
        .raise_for_status()
        .json()
    )
    return drive_session(grant["access_token"])


def drive_session(access_token: str) -> httpx.Client:
    return httpx.Client(
        base_url=DRIVE_URL,
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=TIMEOUT_SECONDS,
    )


def list_files(client: httpx.Client) -> Iterator[dict[str, Any]]:
    params: dict[str, Any] = {
        "q": FILES_QUERY,
        "fields": FILE_FIELDS,
        "pageSize": PAGE_SIZE,
        "supportsAllDrives": True,
        "includeItemsFromAllDrives": True,
    }
    while True:
        page = client.get("/files", params=params).raise_for_status().json()
        yield from page["files"]
        if "nextPageToken" not in page:
            return
        params["pageToken"] = page["nextPageToken"]


def watch_changes(client: httpx.Client, channel_id: UUID, token: str) -> Channel:
    page_token = (
        client.get("/changes/startPageToken")
        .raise_for_status()
        .json()["startPageToken"]
    )
    expiration = datetime.now(UTC) + CHANNEL_TTL
    channel = (
        client.post(
            "/changes/watch",
            params={
                "pageToken": page_token,
                "supportsAllDrives": True,
                "includeItemsFromAllDrives": True,
            },
            json={
                "id": str(channel_id),
                "type": "web_hook",
                "address": GOOGLE_WEBHOOK_URL,
                "token": token,
                "expiration": int(expiration.timestamp() * 1000),
            },
        )
        .raise_for_status()
        .json()
    )
    return Channel(
        channel["resourceId"],
        datetime.fromtimestamp(int(channel["expiration"]) / 1000, UTC),
    )


def stop_channel(client: httpx.Client, channel_id: UUID, resource_id: str) -> None:
    client.post(
        "/channels/stop", json={"id": str(channel_id), "resourceId": resource_id}
    )


def file_text(client: httpx.Client, file: dict[str, Any]) -> str:
    if file["mimeType"] == GOOGLE_DOC:
        return (
            client.get(
                f"/files/{file['id']}/export", params={"mimeType": "text/markdown"}
            )
            .raise_for_status()
            .text
        )
    content = (
        client.get(
            f"/files/{file['id']}", params={"alt": "media", "supportsAllDrives": True}
        )
        .raise_for_status()
        .content
    )
    return pdf_text(content)


def pdf_text(content: bytes) -> str:
    try:
        pages = PdfReader(BytesIO(content)).pages
        text = "\n\n".join(page.extract_text() or "" for page in pages)
    except PyPdfError:
        return ""
    return text.replace("\x00", "")
