from ariadna.retrieval import CHUNK_OVERLAP, CHUNK_SIZE, chunk_text


def test_chunks_overlap_and_cover_the_whole_text():
    text = "".join(chr(97 + i % 26) for i in range(2100))
    chunks = chunk_text(text)
    assert all(len(chunk) <= CHUNK_SIZE for chunk in chunks)
    assert chunks[0][-CHUNK_OVERLAP:] == chunks[1][:CHUNK_OVERLAP]
    assert chunks[0] + "".join(chunk[CHUNK_OVERLAP:] for chunk in chunks[1:]) == text


def test_short_text_is_a_single_chunk():
    assert chunk_text("hola") == ["hola"]
