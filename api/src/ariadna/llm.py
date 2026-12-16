import json
import logging
import time
from collections.abc import Callable, Iterator
from typing import Any, NamedTuple

import litellm
from litellm.exceptions import (
    APIConnectionError,
    APIError,
    BadGatewayError,
    InternalServerError,
    RateLimitError,
    ServiceUnavailableError,
    Timeout,
)

from ariadna.config import CHAT_MODEL, EMBEDDING_MODEL, JUDGE_MODEL, RERANK_MODEL

REASONING_EFFORT = "none"
ANSWER_TIMEOUT_SECONDS = 60
ANSWER_MAX_TOKENS = 800
RETRY_ATTEMPTS = 4
RETRY_FIRST_WAIT_SECONDS = 2.0
RETRY_MAX_WAIT_SECONDS = 60.0
PROVIDER_ERRORS = (
    RateLimitError,
    Timeout,
    APIConnectionError,
    APIError,
    ServiceUnavailableError,
    InternalServerError,
    BadGatewayError,
)

logger = logging.getLogger(__name__)

litellm.suppress_debug_info = True
litellm.drop_params = True


def complete(messages: list[dict[str, str]]) -> str:
    response = litellm.completion(
        model=CHAT_MODEL, messages=messages, reasoning_effort=REASONING_EFFORT
    )
    return response.choices[0].message.content


def judge(messages: list[dict[str, str]]) -> str:
    response = litellm.completion(
        model=JUDGE_MODEL, messages=messages, response_format={"type": "json_object"}
    )
    return response.choices[0].message.content


def count_tokens(messages: list[dict[str, str]]) -> int:
    return litellm.token_counter(model=CHAT_MODEL, messages=messages)


class ToolCall(NamedTuple):
    id: str
    name: str
    arguments: dict[str, Any]


def agent_step(
    messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None
) -> Iterator[str | ToolCall]:
    chunks = []
    for chunk in litellm.completion(
        model=CHAT_MODEL,
        messages=messages,
        tools=tools,
        reasoning_effort=REASONING_EFFORT,
        stream=True,
        timeout=ANSWER_TIMEOUT_SECONDS,
        max_tokens=ANSWER_MAX_TOKENS,
    ):
        chunks.append(chunk)
        if text := chunk.choices[0].delta.content:
            yield text
    message = litellm.stream_chunk_builder(chunks, messages=messages).choices[0].message
    for call in message.tool_calls or []:
        yield ToolCall(
            call.id, call.function.name, json.loads(call.function.arguments or "{}")
        )


def stream(messages: list[dict[str, str]]) -> Iterator[str]:
    for chunk in litellm.completion(
        model=CHAT_MODEL,
        messages=messages,
        reasoning_effort=REASONING_EFFORT,
        stream=True,
        timeout=ANSWER_TIMEOUT_SECONDS,
        max_tokens=ANSWER_MAX_TOKENS,
    ):
        if text := chunk.choices[0].delta.content:
            yield text


def retrying[Result](
    call: Callable[[], Result],
    errors: tuple[type[Exception], ...] = PROVIDER_ERRORS,
    attempts: int = RETRY_ATTEMPTS,
    first_wait: float = RETRY_FIRST_WAIT_SECONDS,
    sleep: Callable[[float], None] = time.sleep,
) -> Result:
    for attempt in range(1, attempts + 1):
        try:
            return call()
        except errors as error:
            if attempt == attempts:
                raise
            wait = min(first_wait * 2 ** (attempt - 1), RETRY_MAX_WAIT_SECONDS)
            logger.warning("%s, retrying in %.0f s", type(error).__name__, wait)
            sleep(wait)
    raise AssertionError("unreachable")


def embed(texts: list[str], dimensions: int | None = None) -> list[list[float]]:
    response = retrying(
        lambda: litellm.embedding(
            model=EMBEDDING_MODEL, input=texts, dimensions=dimensions
        )
    )
    return [item["embedding"] for item in response.data]


def rerank(query: str, documents: list[str], top_n: int) -> list[int]:
    response = litellm.rerank(
        model=RERANK_MODEL, query=query, documents=documents, top_n=top_n
    )
    results = sorted(
        response.results or [],
        key=lambda item: item["relevance_score"],
        reverse=True,
    )
    return [item["index"] for item in results]


if __name__ == "__main__":
    question = "Responde con una sola palabra: ¿de qué color es el cielo despejado?"
    print(CHAT_MODEL, "=>", complete([{"role": "user", "content": question}]))
    print(EMBEDDING_MODEL, "=>", len(embed(["hola"])[0]), "dimensiones")
