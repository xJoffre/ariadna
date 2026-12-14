import re

CHUNK_SIZE = 800
CHUNK_OVERLAP = 200
CHUNKING_STRATEGY = "markdown_sections"

HEADING = re.compile(r"^\s{0,3}(#{1,6})\s+(.+?)\s*$")
FENCE = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")


def parse_heading(line: str) -> tuple[int, str] | None:
    match = HEADING.match(line)
    if match is None:
        return None
    title = re.sub(r"\s+#+$", "", match.group(2)).strip()
    if not title:
        return None
    return len(match.group(1)), title


def parse_fence(line: str) -> tuple[str, int] | None:
    match = FENCE.match(line)
    if match is None:
        return None
    marker, rest = match.group(1), match.group(2)
    if marker[0] == "`" and "`" in rest:
        return None
    return marker[0], len(marker)


def is_closing_fence(line: str, fence: tuple[str, int]) -> bool:
    stripped = line.strip()
    return len(stripped) >= fence[1] and set(stripped) == {fence[0]}


def split_sections(text: str) -> list[tuple[str, list[str]]]:
    sections: list[tuple[str, list[str]]] = []
    stack: list[tuple[int, str]] = []
    prefix = ""
    current_lines: list[str] = []
    fence: tuple[str, int] | None = None
    for line in text.splitlines():
        if fence is not None:
            current_lines.append(line)
            if is_closing_fence(line, fence):
                fence = None
            continue
        opened = parse_fence(line)
        if opened is not None:
            fence = opened
            current_lines.append(line)
            continue
        heading = parse_heading(line)
        if heading is not None:
            if current_lines:
                sections.append((prefix, current_lines))
            while stack and stack[-1][0] >= heading[0]:
                stack.pop()
            stack.append(heading)
            prefix = " > ".join(title for _, title in stack)
            current_lines = []
            continue
        current_lines.append(line)
    if current_lines:
        sections.append((prefix, current_lines))
    return sections


def split_blocks(lines: list[str]) -> list[str]:
    blocks: list[str] = []
    current: list[str] = []
    kind = ""
    fence: tuple[str, int] | None = None

    def flush() -> None:
        nonlocal kind
        if current:
            blocks.append("\n".join(current))
            current.clear()
        kind = ""

    for line in lines:
        if fence is not None:
            current.append(line)
            if is_closing_fence(line, fence):
                flush()
                fence = None
            continue
        opened = parse_fence(line)
        if opened is not None:
            flush()
            fence = opened
            kind = "fence"
            current.append(line)
            continue
        if not line.strip():
            flush()
            continue
        if line.lstrip().startswith("|"):
            if kind != "table":
                flush()
                kind = "table"
            current.append(line)
            continue
        if kind != "text":
            flush()
            kind = "text"
        current.append(line)
    flush()
    return blocks


def section_header(prefix: str) -> str:
    if not prefix:
        return ""
    if len(prefix) + 2 >= CHUNK_SIZE:
        prefix = prefix[: CHUNK_SIZE // 2]
    return f"{prefix}\n\n"


def split_block(block: str, header: str) -> list[str]:
    window = CHUNK_SIZE - len(header)
    overlap = min(CHUNK_OVERLAP, max(window - 1, 0))
    step = max(window - overlap, 1)
    starts = range(0, max(len(block) - overlap, 1), step)
    return [f"{header}{block[start : start + window]}" for start in starts]


def pack_section(prefix: str, blocks: list[str]) -> list[str]:
    header = section_header(prefix)
    chunks: list[str] = []
    current: list[str] = []
    current_len = 0
    for block in blocks:
        if len(header) + len(block) > CHUNK_SIZE:
            if current:
                chunks.append(header + "\n\n".join(current))
                current = []
                current_len = 0
            chunks.extend(split_block(block, header))
            continue
        added_len = len(block) if not current else 2 + len(block)
        base_len = len(header) if not current else current_len
        if base_len + added_len <= CHUNK_SIZE:
            current.append(block)
            current_len = base_len + added_len
        else:
            chunks.append(header + "\n\n".join(current))
            current = [block]
            current_len = len(header) + len(block)
    if current:
        chunks.append(header + "\n\n".join(current))
    return chunks


def chunk_text(text: str) -> list[str]:
    chunks: list[str] = []
    for prefix, lines in split_sections(text):
        blocks = split_blocks(lines)
        if blocks:
            chunks.extend(pack_section(prefix, blocks))
    return chunks
