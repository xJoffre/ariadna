import hashlib
import hmac
import time
from collections.abc import Iterator
from typing import Any, NamedTuple
from urllib.parse import urlencode

import httpx
import jwt

from ariadna.accounts import AccessDenied
from ariadna.config import (
    GITHUB_APP_ID,
    GITHUB_APP_PRIVATE_KEY,
    GITHUB_APP_SLUG,
    GITHUB_CLIENT_ID,
    GITHUB_CLIENT_SECRET,
    GITHUB_WEBHOOK_SECRET,
)

AUTHORIZE_URL = "https://github.com/login/oauth/authorize"
TOKEN_URL = "https://github.com/login/oauth/access_token"
INSTALL_URL = f"https://github.com/apps/{GITHUB_APP_SLUG}/installations/new"
API_URL = "https://api.github.com"
API_MEDIA_TYPE = "application/vnd.github+json"
APP_TOKEN_TTL_SECONDS = 540
CLOCK_SKEW_SECONDS = 60
PAGE_SIZE = 100
TOKEN_MARGIN_SECONDS = 300


class GitHubUser(NamedTuple):
    id: int
    email: str
    name: str
    tokens: dict[str, Any]


def api_client(token: str) -> httpx.Client:
    return httpx.Client(
        base_url=API_URL,
        headers={"Authorization": f"Bearer {token}", "Accept": API_MEDIA_TYPE},
    )


def authorize_url(state: str) -> str:
    return (
        f"{AUTHORIZE_URL}?{urlencode({'client_id': GITHUB_CLIENT_ID, 'state': state})}"
    )


def install_url(state: str) -> str:
    return f"{INSTALL_URL}?{urlencode({'state': state})}"


def user_tokens(fields: dict[str, str]) -> dict[str, Any] | None:
    grant = (
        httpx.post(
            TOKEN_URL,
            data={
                "client_id": GITHUB_CLIENT_ID,
                "client_secret": GITHUB_CLIENT_SECRET,
                **fields,
            },
            headers={"Accept": "application/json"},
        )
        .raise_for_status()
        .json()
    )
    if "access_token" not in grant:
        return None
    tokens = {"access_token": grant["access_token"]}
    if "refresh_token" in grant:
        tokens["refresh_token"] = grant["refresh_token"]
        tokens["expires_at"] = time.time() + grant["expires_in"]
    return tokens


def refreshed(tokens: dict[str, Any]) -> dict[str, Any] | None:
    if tokens.get("expires_at", float("inf")) > time.time() + TOKEN_MARGIN_SECONDS:
        return None
    renewed = user_tokens(
        {"grant_type": "refresh_token", "refresh_token": tokens["refresh_token"]}
    )
    if renewed is None:
        raise RuntimeError("the GitHub refresh token was rejected")
    return renewed


def create_issue(token: str, repository: str, title: str, body: str) -> dict[str, Any]:
    with api_client(token) as client:
        issue = (
            client.post(
                f"/repos/{repository}/issues", json={"title": title, "body": body}
            )
            .raise_for_status()
            .json()
        )
    return {"url": issue["html_url"], "number": issue["number"]}


def fetch_user(code: str) -> GitHubUser:
    tokens = user_tokens({"code": code})
    if tokens is None:
        raise AccessDenied("github_rejected_code")
    with api_client(tokens["access_token"]) as client:
        account = client.get("/user").raise_for_status().json()
        emails = client.get("/user/emails").raise_for_status().json()
    email = next(
        (entry["email"] for entry in emails if entry["primary"] and entry["verified"]),
        None,
    )
    if email is None:
        raise AccessDenied("no_verified_email")
    return GitHubUser(account["id"], email, account["name"] or account["login"], tokens)


def verify_signature(body: bytes, signature: str | None) -> None:
    digest = hmac.new(GITHUB_WEBHOOK_SECRET.encode(), body, hashlib.sha256).hexdigest()
    if signature is None or not hmac.compare_digest(signature, f"sha256={digest}"):
        raise AccessDenied("invalid_signature")


def app_client() -> httpx.Client:
    now = int(time.time())
    token = jwt.encode(
        {
            "iat": now - CLOCK_SKEW_SECONDS,
            "exp": now + APP_TOKEN_TTL_SECONDS,
            "iss": GITHUB_APP_ID,
        },
        GITHUB_APP_PRIVATE_KEY,
        algorithm="RS256",
    )
    return api_client(token)


def installation_client(installation_id: str) -> httpx.Client:
    with app_client() as client:
        grant = client.post(f"/app/installations/{installation_id}/access_tokens")
    return api_client(grant.raise_for_status().json()["token"])


def installation_account(installation_id: int) -> dict[str, Any]:
    with app_client() as client:
        installation = client.get(f"/app/installations/{installation_id}")
    return installation.raise_for_status().json()["account"]


def is_organization_admin(
    installation_id: int, organization: str, github_user_id: int
) -> bool:
    with installation_client(str(installation_id)) as client:
        login = client.get(f"/user/{github_user_id}").raise_for_status().json()["login"]
        response = client.get(f"/orgs/{organization}/memberships/{login}")
    if response.status_code == httpx.codes.NOT_FOUND:
        return False
    membership = response.raise_for_status().json()
    return membership["state"] == "active" and membership["role"] == "admin"


def paginate(
    client: httpx.Client,
    url: str,
    key: str | None = None,
    params: dict[str, Any] | None = None,
) -> Iterator[dict[str, Any]]:
    next_url: str | None = url
    query: dict[str, Any] | None = {**(params or {}), "per_page": PAGE_SIZE}
    while next_url:
        response = client.get(next_url, params=query).raise_for_status()
        page = response.json()
        yield from page[key] if key else page
        next_url = response.links.get("next", {}).get("url")
        query = None
