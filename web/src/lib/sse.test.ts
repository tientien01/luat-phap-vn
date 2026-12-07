// Source: module contract `readSSE` (server sends `event: <name>\ndata: <json>\n\n`).
import { describe, expect, it } from "vitest";
import { readSSE } from "./sse";

const enc = new TextEncoder();
function stream(chunks: Uint8Array[]) {
  return new ReadableStream<Uint8Array>({
    start(c) {
      chunks.forEach((x) => c.enqueue(x));
      c.close();
    },
  });
}
async function collect(body: ReadableStream<Uint8Array>) {
  const out: { event: string; data: unknown }[] = [];
  for await (const e of readSSE(body)) out.push(e);
  return out;
}

const wire =
  'event: token\ndata: {"text":"Xin đ"}\n\n' +
  "event: retry\ndata: {}\n\n" +
  'event: done\ndata: {"answer":"đồng","n":1}\n\n';
const expected = [
  { event: "token", data: { text: "Xin đ" } },
  { event: "retry", data: {} },
  { event: "done", data: { answer: "đồng", n: 1 } },
];

describe("readSSE", () => {
  it("parses events with JSON data", async () => {
    expect(await collect(stream([enc.encode(wire)]))).toEqual(expected);
  });

  it("handles chunks split at every byte, including inside a multi-byte char", async () => {
    const bytes = enc.encode(wire);
    const chunks = Array.from(bytes, (_, i) => bytes.slice(i, i + 1));
    expect(await collect(stream(chunks))).toEqual(expected);
  });

  it("accepts CRLF line endings", async () => {
    const crlf = wire.replaceAll("\n", "\r\n");
    expect(await collect(stream([enc.encode(crlf)]))).toEqual(expected);
  });
});
