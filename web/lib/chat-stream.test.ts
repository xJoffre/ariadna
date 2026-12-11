import { expect, test } from "vitest";

import { readEvents } from "./chat-stream";

function streamOf(chunks: string[]): ReadableStream<string> {
  return new ReadableStream({
    start(controller) {
      chunks.forEach((chunk) => controller.enqueue(chunk));
      controller.close();
    },
  });
}

test("events split across chunks are read whole and in order", async () => {
  const events: unknown[] = [];
  await readEvents(
    streamOf([
      'data: {"type":"sources","sources":[]}\n\ndata: {"type":"tok',
      'en","text":"Hola"}\n\n',
      'data: {"type":"done"}\n\n',
    ]),
    (event) => events.push(event),
  );
  expect(events).toEqual([
    { type: "sources", sources: [] },
    { type: "token", text: "Hola" },
    { type: "done" },
  ]);
});

test("an event that does not match the contract is rejected", async () => {
  await expect(readEvents(streamOf(['data: {"type":"token"}\n\n']), () => {})).rejects.toThrow();
});
