import { expect, test } from "vitest";

import { citedNumbers, splitCitations } from "./citations";

const KNOWN = new Set([1, 2]);

test("known citations become parts and the rest stays text", () => {
  expect(splitCitations("Los jueves [1] y [2].", KNOWN)).toEqual([
    { kind: "text", text: "Los jueves " },
    { kind: "cite", number: 1 },
    { kind: "text", text: " y " },
    { kind: "cite", number: 2 },
    { kind: "text", text: "." },
  ]);
});

test("a list of citations is split into one part each", () => {
  expect(splitCitations("Así es [1, 2]", KNOWN)).toEqual([
    { kind: "text", text: "Así es " },
    { kind: "cite", number: 1 },
    { kind: "cite", number: 2 },
  ]);
});

test("a number that was not retrieved is never linked", () => {
  expect(splitCitations("Inventado [7].", KNOWN)).toEqual([{ kind: "text", text: "Inventado [7]." }]);
  expect(citedNumbers("Inventado [7] y real [2].", KNOWN)).toEqual(new Set([2]));
});
