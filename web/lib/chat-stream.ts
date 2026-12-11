import { getAskUrl } from "@/api/client";
import { ChatEvent, type ChatEventOutput } from "@/api/model";

import { API_URL } from "./config";

export class ChatRequestError extends Error {
  constructor(readonly status: number) {
    super(`chat request failed with status ${status}`);
  }
}

export async function readEvents(
  stream: ReadableStream<string>,
  onEvent: (event: ChatEventOutput) => void,
): Promise<void> {
  const reader = stream.getReader();
  let buffer = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) return;
    buffer += value;
    const messages = buffer.split("\n\n");
    buffer = messages.pop() ?? "";
    for (const message of messages) {
      if (message.startsWith("data: ")) onEvent(ChatEvent.parse(JSON.parse(message.slice(6))));
    }
  }
}

export async function streamChat(
  question: string,
  signal: AbortSignal,
  onEvent: (event: ChatEventOutput) => void,
): Promise<void> {
  const response = await fetch(`${API_URL}${getAskUrl()}`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
    signal,
  });
  if (!response.ok || !response.body) throw new ChatRequestError(response.status);
  await readEvents(response.body.pipeThrough(new TextDecoderStream()), onEvent);
}
