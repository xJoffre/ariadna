import re
from typing import Any

from ariadna import agent, credentials, github, slack
from ariadna.accounts import Context
from ariadna.actions import Executor, Scoped

REPOSITORY = re.compile(r"[A-Za-z0-9-]+/(?!\.\.?$)[\w.-]+")


def tokens_for(scoped: Scoped, context: Context, provider: str) -> dict[str, Any]:
    with scoped() as connection:
        tokens = credentials.load(connection, context.user_id, provider)
        if tokens is None:
            raise RuntimeError(f"{provider} is not connected for this user")
        if provider == "github" and (renewed := github.refreshed(tokens)):
            credentials.save(connection, context.user_id, provider, renewed)
            return renewed
    return tokens


def create_github_issue(
    scoped: Scoped, context: Context, arguments: dict[str, Any]
) -> dict[str, Any]:
    repository = str(arguments.get("repository", ""))
    if not REPOSITORY.fullmatch(repository):
        raise ValueError(f"invalid repository {repository!r}")
    token = tokens_for(scoped, context, "github")["access_token"]
    return github.create_issue(
        token, repository, str(arguments["title"]), str(arguments.get("body", ""))
    )


def post_slack_message(
    scoped: Scoped, context: Context, arguments: dict[str, Any]
) -> dict[str, Any]:
    token = tokens_for(scoped, context, "slack")["access_token"]
    return slack.post_message(token, str(arguments["channel"]), str(arguments["text"]))


EXECUTORS: dict[str, Executor] = {
    agent.ISSUE_TOOL: create_github_issue,
    agent.MESSAGE_TOOL: post_slack_message,
}
