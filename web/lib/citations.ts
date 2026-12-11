export type Part = { kind: "text"; text: string } | { kind: "cite"; number: number };

const CITATION = /\[(\d+(?:\s*,\s*\d+)*)\]/g;

export function splitCitations(text: string, known: ReadonlySet<number>): Part[] {
  const parts: Part[] = [];
  let cursor = 0;
  for (const match of text.matchAll(CITATION)) {
    const numbers = match[1].split(",").map(Number);
    if (!numbers.every((number) => known.has(number))) continue;
    if (match.index > cursor) parts.push({ kind: "text", text: text.slice(cursor, match.index) });
    parts.push(...numbers.map((number) => ({ kind: "cite" as const, number })));
    cursor = match.index + match[0].length;
  }
  if (cursor < text.length) parts.push({ kind: "text", text: text.slice(cursor) });
  return parts;
}

export function citedNumbers(text: string, known: ReadonlySet<number>): Set<number> {
  return new Set(
    splitCitations(text, known).flatMap((part) => (part.kind === "cite" ? [part.number] : [])),
  );
}
