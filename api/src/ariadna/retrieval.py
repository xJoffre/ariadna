CHUNK_SIZE = 800
CHUNK_OVERLAP = 200


def chunk_text(text: str) -> list[str]:
    step = CHUNK_SIZE - CHUNK_OVERLAP
    starts = range(0, max(len(text) - CHUNK_OVERLAP, 1), step)
    return [text[start : start + CHUNK_SIZE] for start in starts]
