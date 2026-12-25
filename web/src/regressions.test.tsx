// Sources: review findings 1-6 on the M6b SPA; docs/product/api-ui.md §9-§10.
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import App from "./App";
import fine from "./fixtures/ask-fine.json";
import { t } from "./strings";

const enc = new TextEncoder();
const sse = (event: string, data: unknown) => `event: ${event}\ndata: ${JSON.stringify(data)}\n\n`;
const stream = (full: unknown) =>
  new Response(new ReadableStream({ start(c) { c.enqueue(enc.encode(sse("done", full))); c.close(); } }), {
    status: 200,
    headers: { "content-type": "text/event-stream" },
  });

let signals: (AbortSignal | null | undefined)[] = [];
function mockAsk(respond: () => Response) {
  signals = [];
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string, init?: RequestInit) => {
      if (String(url).endsWith("/api/health")) return Response.json({ status: "ok" });
      if (String(url).endsWith("/api/ask")) {
        signals.push(init?.signal);
        return respond();
      }
      throw new Error(`unexpected fetch ${url}`);
    }),
  );
}
async function ask(q: string) {
  const user = userEvent.setup();
  await user.type(screen.getByRole("textbox", { name: t.questionLabel }), q);
  await user.click(screen.getByRole("button", { name: t.send }));
  return user;
}

beforeEach(() => localStorage.clear());
afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

it("finding 1: out-of-range or non-numeric #cite-N links render as plain text", async () => {
  mockAsk(() => stream({ ...fine, answer: "A B [bad99](#cite-99) C [badabc](#cite-abc)" }));
  render(<App />);
  await ask("x");
  expect(await screen.findByRole("button", { name: t.citation(1) })).toBeInTheDocument();
  expect(screen.getByText(/bad99/)).toBeInTheDocument();
  expect(screen.getByText(/badabc/)).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: /bad99|badabc/ })).not.toBeInTheDocument();
  expect(screen.queryByRole("link", { name: /bad99|badabc/ })).not.toBeInTheDocument();
  expect(screen.getAllByRole("button", { name: /^Nguồn \d+$/ })).toHaveLength(1);
});

it("finding 2: markdown images in the answer render no <img>", async () => {
  mockAsk(() => stream({ ...fine, answer: "Có ảnh ![a](https://evil.example/p.png)" }));
  const { container } = render(<App />);
  await ask("x");
  await screen.findByRole("button", { name: t.citation(1) });
  expect(container.querySelector("img")).toBeNull();
});

it("finding 3: localStorage.setItem throwing does not break asking or the recent list", async () => {
  vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
    throw new DOMException("quota", "QuotaExceededError");
  });
  mockAsk(() => stream(fine));
  render(<App />);
  await ask("câu hỏi lưu");
  expect(await screen.findByRole("button", { name: t.citation(1) })).toBeInTheDocument();
  const nav = screen.getByRole("navigation", { name: t.recent });
  expect(within(nav).getByRole("button", { name: "Câu hỏi lưu" })).toBeInTheDocument();
});

it("finding 4: opening a chip moves focus into the sources panel; Escape returns it to the chip", async () => {
  mockAsk(() => stream(fine));
  render(<App />);
  const user = await ask("x");
  const chip = await screen.findByRole("button", { name: t.citation(1) });
  await user.click(chip);
  const panel = screen.getByRole("complementary", { name: t.sources });
  await waitFor(() => expect(panel).toContainElement(document.activeElement as HTMLElement));
  await user.keyboard("{Escape}");
  expect(screen.queryByRole("complementary", { name: t.sources })).not.toBeInTheDocument();
  expect(chip).toHaveFocus();
});

it("finding 5: 503 + Retry-After is a generic error; 429 + Retry-After is rate-limited", async () => {
  mockAsk(() => new Response("down", { status: 503, headers: { "Retry-After": "5" } }));
  const first = render(<App />);
  await ask("x");
  expect(await screen.findByText(t.error)).toBeInTheDocument();
  expect(screen.queryByText(t.rateLimited(5))).not.toBeInTheDocument();
  first.unmount();

  mockAsk(() => new Response("slow", { status: 429, headers: { "Retry-After": "30" } }));
  render(<App />);
  await ask("x");
  expect(await screen.findByText(t.rateLimited(30))).toBeInTheDocument();
});

it("finding 6: new chat during streaming aborts the in-flight ask", async () => {
  mockAsk(
    () => new Response(new ReadableStream({ start() {} }), { status: 200, headers: { "content-type": "text/event-stream" } }),
  );
  render(<App />);
  const user = await ask("x");
  await waitFor(() => expect(signals).toHaveLength(1));
  expect(signals[0]?.aborted).toBe(false);
  await user.click(screen.getByRole("button", { name: t.newChat }));
  expect(signals[0]?.aborted).toBe(true);
});
