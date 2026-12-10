import heapq
import math
from typing import NamedTuple

CHUNK_SIZE = 800
CHUNK_OVERLAP = 200


class Chunk(NamedTuple):
    source: str
    text: str
    vector: list[float]


def chunk_text(text: str) -> list[str]:
    step = CHUNK_SIZE - CHUNK_OVERLAP
    starts = range(0, max(len(text) - CHUNK_OVERLAP, 1), step)
    return [text[start : start + CHUNK_SIZE] for start in starts]


def cosine(a: list[float], b: list[float]) -> float:
    return math.sumprod(a, b) / math.sqrt(math.sumprod(a, a) * math.sumprod(b, b))


def rank(query: list[float], chunks: list[Chunk], k: int) -> list[Chunk]:
    return heapq.nlargest(k, chunks, key=lambda chunk: cosine(query, chunk.vector))
