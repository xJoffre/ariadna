from ariadna.retrieval import CHUNK_OVERLAP, CHUNK_SIZE, Chunk, chunk_text, rank


def test_chunks_overlap_and_cover_the_whole_text():
    text = "".join(chr(97 + i % 26) for i in range(2100))
    chunks = chunk_text(text)
    assert all(len(chunk) <= CHUNK_SIZE for chunk in chunks)
    assert chunks[0][-CHUNK_OVERLAP:] == chunks[1][:CHUNK_OVERLAP]
    assert chunks[0] + "".join(chunk[CHUNK_OVERLAP:] for chunk in chunks[1:]) == text


def test_short_text_is_a_single_chunk():
    assert chunk_text("hola") == ["hola"]


def test_rank_returns_the_k_most_similar_chunks():
    chunks = [
        Chunk("a.md", "a", [1.0, 0.0]),
        Chunk("b.md", "b", [0.6, 0.8]),
        Chunk("c.md", "c", [0.0, 1.0]),
    ]
    assert [chunk.source for chunk in rank([1.0, 0.1], chunks, 2)] == ["a.md", "b.md"]
