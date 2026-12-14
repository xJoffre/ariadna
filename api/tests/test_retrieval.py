from ariadna.retrieval import CHUNK_OVERLAP, CHUNK_SIZE, chunk_text


def test_chunks_overlap_and_cover_the_whole_text() -> None:
    text = "".join(chr(97 + i % 26) for i in range(2100))
    chunks = chunk_text(text)
    assert all(len(chunk) <= CHUNK_SIZE for chunk in chunks)
    assert chunks[0][-CHUNK_OVERLAP:] == chunks[1][:CHUNK_OVERLAP]
    assert chunks[0] + "".join(chunk[CHUNK_OVERLAP:] for chunk in chunks[1:]) == text


def test_short_text_is_a_single_chunk() -> None:
    assert chunk_text("hola") == ["hola"]


def test_heading_path_prefix_and_section_boundaries() -> None:
    text = (
        "Preambulo sin encabezado.\n\n"
        "# Presupuesto de AWS 2027\n\n"
        "Resumen anual.\n\n"
        "## Desglose\n\n"
        "Detalle por servicio.\n\n"
        "### Fargate\n\n"
        "Coste de contenedores.\n\n"
        "## Seguimiento\n\n"
        "Revision mensual."
    )
    chunks = chunk_text(text)
    assert chunks == [
        "Preambulo sin encabezado.",
        "Presupuesto de AWS 2027\n\nResumen anual.",
        "Presupuesto de AWS 2027 > Desglose\n\nDetalle por servicio.",
        "Presupuesto de AWS 2027 > Desglose > Fargate\n\nCoste de contenedores.",
        "Presupuesto de AWS 2027 > Seguimiento\n\nRevision mensual.",
    ]
    assert all(len(chunk) <= CHUNK_SIZE for chunk in chunks)


def test_table_is_never_split_across_chunks() -> None:
    intro = "A" * 420
    rows = "\n".join(
        f"| Servicio {i:02d} | {1000 + i} EUR | Nota de ejemplo {i:02d} |"
        for i in range(9)
    )
    table = "| Servicio | Coste | Notas |\n|---|---:|---|\n" + rows
    outro = "B" * 420
    text = f"# Costes\n\n{intro}\n\n{table}\n\n{outro}"
    chunks = chunk_text(text)
    assert all(len(chunk) <= CHUNK_SIZE for chunk in chunks)
    assert len(chunks) == 3
    assert table in chunks[1]
    assert chunks[1].startswith("Costes\n\n")


def test_code_block_stays_whole_and_ignores_hash_headings() -> None:
    intro = "C" * 350
    code = (
        "   ```bash\n"
        "   # Comentario que no es encabezado\n"
        "   ## Otro comentario con almohadillas\n\n"
        "   echo " + ("x" * 280) + "\n"
        "   ```"
    )
    tilde_code = "~~~\n# Tambien dentro de virgulillas\necho ok\n~~~"
    outro = "D" * 350
    text = f"# Runbook\n\n## Pasos\n\n{intro}\n\n{code}\n\n{tilde_code}\n\n{outro}"
    chunks = chunk_text(text)
    assert all(len(chunk) <= CHUNK_SIZE for chunk in chunks)
    assert all(chunk.startswith("Runbook > Pasos\n\n") for chunk in chunks)
    assert any(code in chunk for chunk in chunks)
    assert any(tilde_code in chunk for chunk in chunks)
    assert not any(
        "Comentario que no es encabezado" in chunk.splitlines()[0] for chunk in chunks
    )


def test_oversized_block_splits_with_sliding_window_and_prefix() -> None:
    block = "".join(chr(97 + i % 26) for i in range(1800))
    text = f"# Guia\n\n## Larga\n\n{block}"
    header = "Guia > Larga\n\n"
    chunks = chunk_text(text)
    assert len(chunks) >= 3
    assert all(len(chunk) <= CHUNK_SIZE for chunk in chunks)
    assert all(chunk.startswith(header) for chunk in chunks)
    bodies = [chunk.removeprefix(header) for chunk in chunks]
    assert bodies[0][-CHUNK_OVERLAP:] == bodies[1][:CHUNK_OVERLAP]
    assert bodies[0] + "".join(body[CHUNK_OVERLAP:] for body in bodies[1:]) == block


def test_plain_text_without_headings_packs_blocks_within_limit() -> None:
    p1 = "Primero " * 40
    p2 = "Segundo " * 40
    p3 = "Tercero " * 40
    text = f"{p1.strip()}\n\n{p2.strip()}\n\n{p3.strip()}"
    chunks = chunk_text(text)
    assert len(chunks) == 2
    assert all(len(chunk) <= CHUNK_SIZE for chunk in chunks)
    assert chunks[0] == f"{p1.strip()}\n\n{p2.strip()}"
    assert chunks[1] == p3.strip()
