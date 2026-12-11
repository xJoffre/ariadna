import litellm

from ariadna.config import CHAT_MODEL, EMBEDDING_MODEL

REASONING_EFFORT = "none"

litellm.suppress_debug_info = True


def complete(messages: list[dict[str, str]]) -> str:
    response = litellm.completion(
        model=CHAT_MODEL, messages=messages, reasoning_effort=REASONING_EFFORT
    )
    return response.choices[0].message.content


def embed(texts: list[str], dimensions: int | None = None) -> list[list[float]]:
    response = litellm.embedding(
        model=EMBEDDING_MODEL, input=texts, dimensions=dimensions
    )
    return [item["embedding"] for item in response.data]


if __name__ == "__main__":
    question = "Responde con una sola palabra: ¿de qué color es el cielo despejado?"
    print(CHAT_MODEL, "=>", complete([{"role": "user", "content": question}]))
    print(EMBEDDING_MODEL, "=>", len(embed(["hola"])[0]), "dimensiones")
