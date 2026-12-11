from collections.abc import Iterator

import litellm

from ariadna.config import CHAT_MODEL, EMBEDDING_MODEL

REASONING_EFFORT = "none"
ANSWER_TIMEOUT_SECONDS = 60

litellm.suppress_debug_info = True
litellm.drop_params = True


def complete(messages: list[dict[str, str]]) -> str:
    response = litellm.completion(
        model=CHAT_MODEL, messages=messages, reasoning_effort=REASONING_EFFORT
    )
    return response.choices[0].message.content


def stream(messages: list[dict[str, str]]) -> Iterator[str]:
    for chunk in litellm.completion(
        model=CHAT_MODEL,
        messages=messages,
        reasoning_effort=REASONING_EFFORT,
        stream=True,
        timeout=ANSWER_TIMEOUT_SECONDS,
    ):
        if text := chunk.choices[0].delta.content:
            yield text


def embed(texts: list[str], dimensions: int | None = None) -> list[list[float]]:
    response = litellm.embedding(
        model=EMBEDDING_MODEL, input=texts, dimensions=dimensions
    )
    return [item["embedding"] for item in response.data]


if __name__ == "__main__":
    question = "Responde con una sola palabra: ¿de qué color es el cielo despejado?"
    print(CHAT_MODEL, "=>", complete([{"role": "user", "content": question}]))
    print(EMBEDDING_MODEL, "=>", len(embed(["hola"])[0]), "dimensiones")
