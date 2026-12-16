from typing import Any
from urllib.parse import urlencode

import httpx

from ariadna.accounts import AccessDenied
from ariadna.config import SLACK_CLIENT_ID, SLACK_CLIENT_SECRET, SLACK_REDIRECT_URI

AUTHORIZE_URL = "https://slack.com/oauth/v2/authorize"
API_URL = "https://slack.com/api"
USER_SCOPE = "chat:write"


def authorize_url(state: str) -> str:
    query = {
        "client_id": SLACK_CLIENT_ID,
        "user_scope": USER_SCOPE,
        "redirect_uri": SLACK_REDIRECT_URI,
        "state": state,
    }
    return f"{AUTHORIZE_URL}?{urlencode(query)}"


def call(method: str, token: str | None = None, **fields: str) -> dict[str, Any]:
    reply = (
        httpx.post(
            f"{API_URL}/{method}",
            data=fields,
            headers={"Authorization": f"Bearer {token}"} if token else {},
        )
        .raise_for_status()
        .json()
    )
    if not reply["ok"]:
        raise RuntimeError(f"Slack {method}: {reply['error']}")
    return reply


def exchange_code(code: str) -> dict[str, Any]:
    try:
        reply = call(
            "oauth.v2.access",
            client_id=SLACK_CLIENT_ID,
            client_secret=SLACK_CLIENT_SECRET,
            code=code,
            redirect_uri=SLACK_REDIRECT_URI,
        )
    except RuntimeError as error:
        raise AccessDenied("slack_rejected_code") from error
    return {"access_token": reply["authed_user"]["access_token"]}


def post_message(token: str, channel: str, text: str) -> dict[str, Any]:
    reply = call("chat.postMessage", token, channel=channel, text=text)
    return {"channel": reply["channel"], "ts": reply["ts"]}
