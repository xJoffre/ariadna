from typing import NamedTuple
from urllib.parse import urlencode

import httpx

from ariadna.accounts import AccessDenied
from ariadna.config import GITHUB_CLIENT_ID, GITHUB_CLIENT_SECRET

AUTHORIZE_URL = "https://github.com/login/oauth/authorize"
TOKEN_URL = "https://github.com/login/oauth/access_token"
API_URL = "https://api.github.com"


class GitHubUser(NamedTuple):
    id: int
    email: str
    name: str


def authorize_url(state: str) -> str:
    return (
        f"{AUTHORIZE_URL}?{urlencode({'client_id': GITHUB_CLIENT_ID, 'state': state})}"
    )


def fetch_user(code: str) -> GitHubUser:
    grant = (
        httpx.post(
            TOKEN_URL,
            data={
                "client_id": GITHUB_CLIENT_ID,
                "client_secret": GITHUB_CLIENT_SECRET,
                "code": code,
            },
            headers={"Accept": "application/json"},
        )
        .raise_for_status()
        .json()
    )
    if "access_token" not in grant:
        raise AccessDenied("github_rejected_code")
    headers = {
        "Authorization": f"Bearer {grant['access_token']}",
        "Accept": "application/vnd.github+json",
    }
    with httpx.Client(base_url=API_URL, headers=headers) as client:
        account = client.get("/user").raise_for_status().json()
        emails = client.get("/user/emails").raise_for_status().json()
    email = next(
        (entry["email"] for entry in emails if entry["primary"] and entry["verified"]),
        None,
    )
    if email is None:
        raise AccessDenied("no_verified_email")
    return GitHubUser(account["id"], email, account["name"] or account["login"])
