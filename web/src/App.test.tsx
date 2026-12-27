// Sources: docs/product/api-ui.md §9-§10, user-stories US-01..08, DESIGN.md.
// Fetch is mocked with SSE streams built from real API answers (src/fixtures).
import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "./App";
import fine from "./fixtures/ask-fine.json";
import past from "./fixtures/ask-past.json";
import refusal from "./fixtures/ask-refusal.json";
import { t } from "./strings";

type Ask = Record<string, unknown>;
const enc = new TextEncoder();
const sse = (event: string, data: unknown) => `event: ${event}\ndata: ${JSON.stringify(data)}\n\n`;
const askResponse = (full: Ask, tokens: string[] = []) => {
  const body = tokens.map((x) => sse("token", { text: x })).join("") + sse("done", full);
  return new Response(new ReadableStream({ start(c) { c.enqueue(enc.encode(body)); c.close(); } }), {
    status: 200,
    headers: { "content-type": "text/event-stream" },
  });
};
const json = (o: unknown) => Response.json(o);

interface Api {
  ask: (n: number, body: Record<string, unknown>) => Response | Promise<Response>;
  health: () => Response | Promise<Response>;
}
let asks: Record<string, unknown>[] = [];
let feedbacks: Record<string, unknown>[] = [];
let healthCalls = 0;
function mockApi(api: Partial<Api> = {}) {
  asks = [];
  feedbacks = [];
  healthCalls = 0;
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string, init?: RequestInit) => {
      const u = String(url);
      if (u.endsWith("/api/health")) {
        healthCalls++;
        return (api.health ?? (() => json({ status: "ok" })))();
      }
      const body = init?.body ? JSON.parse(String(init.body)) : {};
      if (u.endsWith("/api/ask")) {
        asks.push(body);
        return (api.ask ?? (() => askResponse(fine)))(asks.length, body);
      }
      if (u.endsWith("/api/feedback")) {
        feedbacks.push(body);
        return new Response(null, { status: 204 });
      }
      throw new Error(`unexpected fetch ${u}`);
    }),
  );
}

// deepest element whose text contains the snippet (answers are split around chips)
const deep = (snippet: string) => (_: string, el: Element | null) =>
  !!el && (el.textContent ?? "").includes(snippet) &&
  !Array.from(el.children).some((c) => (c.textContent ?? "").includes(snippet));

async function ask(q: string) {
  const user = userEvent.setup();
  await user.type(screen.getByRole("textbox", { name: t.questionLabel }), q);
  await user.click(screen.getByRole("button", { name: t.send }));
  return user;
}
const FINE_SNIP = "Xe máy vượt đèn đỏ bị phạt tiền từ 800.000 đồng";

beforeEach(() => {
  localStorage.clear();
  mockApi();
});
afterEach(() => {
  vi.unstubAllGlobals();
  vi.useRealTimers();
});

const Q = "Xe máy vượt đèn đỏ bị phạt bao nhiêu?";

describe("first screen (SPEC §10, interview answer 10)", () => {
  it("greets, says what is covered, shows the disclaimer and no example questions", () => {
    render(<App />);
    expect(screen.getByRole("heading", { level: 1, name: t.greeting })).toBeInTheDocument();
    expect(screen.getByText(t.scopeNote)).toBeInTheDocument();
    expect(screen.getByText(t.disclaimer)).toBeInTheDocument();
    expect(screen.queryByText(t.waking)).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /\?$/ })).not.toBeInTheDocument();
  });

  it("the first ask names the conversation in the header and keeps focus in the box", async () => {
    render(<App />);
    const user = userEvent.setup();
    const box = screen.getByRole("textbox", { name: t.questionLabel });
    await user.type(box, `${Q}{Enter}`);
    expect(await screen.findByRole("heading", { level: 1, name: "Xe máy vượt đèn đỏ" })).toBeInTheDocument();
    expect(screen.queryByText(t.greeting)).not.toBeInTheDocument();
    expect(box).toHaveFocus();
    expect(screen.getByText(t.disclaimer)).toBeInTheDocument();
  });
});

describe("asking (US-01, US-02 AC4)", () => {
  it("Enter submits, Shift+Enter does not", async () => {
    render(<App />);
    const user = userEvent.setup();
    const box = screen.getByRole("textbox", { name: t.questionLabel });
    await user.type(box, "câu một{Shift>}{Enter}{/Shift}");
    expect(asks).toHaveLength(0);
    await user.type(box, "{Enter}");
    await waitFor(() => expect(asks).toHaveLength(1));
    expect(asks[0]).toMatchObject({ stream: true });
    expect(String(asks[0].question)).toContain("câu một");
  });

  it("shows the question, loading, streamed tokens before done, then the final answer without a date line", async () => {
    let ctrl!: ReadableStreamDefaultController<Uint8Array>;
    mockApi({
      ask: () =>
        new Response(new ReadableStream({ start: (c) => { ctrl = c; } }), {
          status: 200,
          headers: { "content-type": "text/event-stream" },
        }),
    });
    render(<App />);
    await ask(Q);
    expect((await screen.findAllByText(Q)).length).toBeGreaterThan(0);
    expect(screen.getByText(t.loading)).toBeInTheDocument();

    await act(async () => ctrl.enqueue(enc.encode(sse("token", { text: "Trả lời một phần" }))));
    expect(await screen.findByText(deep("Trả lời một phần"))).toBeInTheDocument();

    await act(async () => {
      ctrl.enqueue(enc.encode(sse("done", fine)));
      ctrl.close();
    });
    expect(await screen.findByText(deep(FINE_SNIP))).toBeInTheDocument();
    expect(screen.queryByText(deep("Trả lời một phần"))).not.toBeInTheDocument();
    expect(screen.queryByText(t.loading)).not.toBeInTheDocument();
    expect(screen.queryByText(/07\/12\/2026/)).not.toBeInTheDocument(); // US-02 AC2: today is not named
  });
});

describe("citations (US-02 AC2/AC4, US-06 AC3)", () => {
  it("chip opens the sources panel with title, path, validity and verbatim content; Escape/close return focus", async () => {
    render(<App />);
    const user = await ask(Q);
    const chip = await screen.findByRole("button", { name: t.citation(1) });
    expect(chip).toHaveAttribute("aria-pressed", "false");
    expect(screen.queryByRole("complementary", { name: t.sources })).not.toBeInTheDocument();

    await user.click(chip);
    const panel = screen.getByRole("complementary", { name: t.sources });
    const c = fine.citations[0];
    expect(chip).toHaveAttribute("aria-pressed", "true");
    expect(panel).toHaveTextContent(c.document_title);
    expect(panel).toHaveTextContent(c.path);
    expect(panel).toHaveTextContent(t.validNow("01/01/2025"));
    for (const line of c.content.split("\n").filter(Boolean)) {
      expect(panel.textContent).toContain(line);
    }

    await user.keyboard("{Escape}");
    expect(screen.queryByRole("complementary", { name: t.sources })).not.toBeInTheDocument();
    expect(chip).toHaveFocus();

    await user.click(chip);
    await user.click(within(screen.getByRole("complementary", { name: t.sources })).getByRole("button", { name: t.close }));
    expect(screen.queryByRole("complementary", { name: t.sources })).not.toBeInTheDocument();
    expect(chip).toHaveFocus();
  });

  it("expired provision shows 'validUntil' with both dates", async () => {
    mockApi({ ask: () => askResponse(past) });
    render(<App />);
    const user = await ask("Ô tô vượt đèn đỏ tháng 3/2021");
    await user.click(await screen.findByRole("button", { name: t.citation(2) }));
    expect(screen.getByRole("complementary", { name: t.sources })).toHaveTextContent(
      t.validUntil("01/01/2020", "01/01/2022"),
    );
  });
});

describe("confidence and refusal (US-02 AC4, US-07)", () => {
  it("low confidence with citations shows the warning; high does not", async () => {
    mockApi({ ask: () => askResponse({ ...fine, confidence: "low" }) });
    const { unmount } = render(<App />);
    await ask("x");
    expect(await screen.findByText(t.lowConfidence)).toBeInTheDocument();
    unmount();
    mockApi();
    render(<App />);
    await ask("x");
    await screen.findByRole("button", { name: t.citation(1) });
    expect(screen.queryByText(t.lowConfidence)).not.toBeInTheDocument();
  });

  it("refusal: no citation buttons, scope hint, no low-confidence warning", async () => {
    mockApi({ ask: () => askResponse(refusal) });
    render(<App />);
    await ask("thời tiết hôm nay");
    expect(await screen.findByText(t.scopeHint)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /^Nguồn \d+$/ })).not.toBeInTheDocument();
    expect(screen.queryByText(t.lowConfidence)).not.toBeInTheDocument();
  });
});

describe("feedback (US-07, interview answer 12)", () => {
  it("helpful is sent at once, with thanks and no form", async () => {
    render(<App />);
    const user = await ask(Q);
    await user.click(await screen.findByRole("button", { name: t.helpful }));
    expect(await screen.findByText(t.thanks)).toBeInTheDocument();
    expect(feedbacks).toEqual([{ trace_id: fine.trace_id, rating: 1 }]);
    expect(screen.queryByRole("textbox", { name: t.commentLabel })).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: t.notHelpful })).toBeDisabled();
  });

  it.each([["sai mức phạt", { comment: "sai mức phạt" }], ["", {}]])(
    "not helpful opens an optional comment (%s)",
    async (comment, extra) => {
      render(<App />);
      const user = await ask(Q);
      await user.click(await screen.findByRole("button", { name: t.notHelpful }));
      expect(feedbacks).toHaveLength(0);
      if (comment) await user.type(screen.getByRole("textbox", { name: t.commentLabel }), comment);
      await user.click(screen.getByRole("button", { name: t.sendFeedback }));
      expect(await screen.findByText(t.thanks)).toBeInTheDocument();
      expect(feedbacks).toEqual([{ trace_id: fine.trace_id, rating: -1, ...extra }]);
    },
  );
});

describe("conversations (SPEC §10 Recent)", () => {
  const nav = () => screen.getByRole("navigation", { name: t.recent });

  it("one entry per conversation; reopening shows its answers without a new ask", async () => {
    const first = render(<App />);
    const user = await ask(Q);
    await screen.findByText(deep(FINE_SNIP));
    await ask("Còn ô tô thì sao?");
    await waitFor(() => expect(screen.getAllByText(deep(FINE_SNIP))).toHaveLength(2));
    expect(within(nav()).getAllByRole("listitem")).toHaveLength(1);
    first.unmount();

    render(<App />); // a reload
    expect(screen.getByText(t.greeting)).toBeInTheDocument();
    await user.click(within(nav()).getByRole("button", { name: "Xe máy vượt đèn đỏ" }));
    expect(screen.getAllByText(deep(FINE_SNIP))).toHaveLength(2);
    expect(asks).toHaveLength(2);
  });

  it("an answer from another day says when it was asked", async () => {
    const turns = [{ question: Q, askedAt: "2026-01-02T05:00:00.000Z", response: fine }];
    localStorage.setItem("ranhluat.history.v1", JSON.stringify([{ id: "a", name: "Cũ", turns }]));
    render(<App />);
    await userEvent.click(within(nav()).getByRole("button", { name: "Cũ" }));
    expect(screen.getByText(t.askedOn("02/01/2026"))).toBeInTheDocument();
  });

  it("renames and deletes; deleting the open one goes back to the first screen", async () => {
    render(<App />);
    const user = await ask(Q);
    await screen.findByText(deep(FINE_SNIP));
    await user.click(screen.getByRole("button", { name: t.rename("Xe máy vượt đèn đỏ") }));
    const input = screen.getByRole("textbox", { name: t.renameLabel });
    await user.clear(input);
    await user.type(input, "Đèn đỏ{Enter}");
    expect(screen.getByRole("heading", { level: 1, name: "Đèn đỏ" })).toBeInTheDocument();
    expect(localStorage.getItem("ranhluat.history.v1")).toContain('"name":"Đèn đỏ"');

    await user.click(screen.getByRole("button", { name: t.remove("Đèn đỏ") }));
    await user.click(screen.getByRole("button", { name: t.cancel }));
    expect(within(nav()).getByRole("button", { name: "Đèn đỏ" })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: t.remove("Đèn đỏ") }));
    await user.click(screen.getByRole("button", { name: t.removeYes }));
    expect(screen.queryByRole("navigation", { name: t.recent })).not.toBeInTheDocument();
    expect(screen.getByText(t.greeting)).toBeInTheDocument();
    expect(localStorage.getItem("ranhluat.history.v1")).toBe("[]");
  });

  it("new chat empties the thread and keeps the old conversation", async () => {
    render(<App />);
    const user = await ask(Q);
    await screen.findByText(deep(FINE_SNIP));
    await user.click(screen.getByRole("button", { name: t.newChat }));
    expect(screen.queryByText(deep(FINE_SNIP))).not.toBeInTheDocument();
    expect(screen.getByText(t.greeting)).toBeInTheDocument();
    expect(within(nav()).getAllByRole("listitem")).toHaveLength(1);
  });

  it("the collapsed sidebar is a rail, and the choice survives a reload", async () => {
    const first = render(<App />);
    await userEvent.click(screen.getByRole("button", { name: t.collapse }));
    expect(screen.queryByText(t.about)).not.toBeInTheDocument();
    first.unmount();
    render(<App />);
    expect(screen.getByRole("button", { name: t.newChat })).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: t.recent }));
    expect(screen.getByText(t.about)).toBeInTheDocument();
  });
});

describe("errors (api-ui §9)", () => {
  it("HTTP 500 shows error and retry re-asks", async () => {
    mockApi({ ask: (n) => (n === 1 ? new Response("boom", { status: 500 }) : askResponse(fine)) });
    render(<App />);
    const user = await ask(Q);
    expect(await screen.findByText(t.error)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: t.retry }));
    await waitFor(() => expect(asks).toHaveLength(2));
    expect(asks[1]).toEqual(asks[0]);
    expect(await screen.findByRole("button", { name: t.citation(1) })).toBeInTheDocument();
  });

  it("SSE error event shows error and retry", async () => {
    mockApi({
      ask: () =>
        new Response(
          new ReadableStream({ start(c) { c.enqueue(enc.encode(sse("error", { detail: "x", trace_id: "t" }))); c.close(); } }),
          { status: 200 },
        ),
    });
    render(<App />);
    await ask(Q);
    expect(await screen.findByText(t.error)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: t.retry })).toBeInTheDocument();
  });

  it("HTTP 429 with Retry-After shows the rate-limit message", async () => {
    mockApi({ ask: () => new Response("slow down", { status: 429, headers: { "Retry-After": "7" } }) });
    render(<App />);
    await ask(Q);
    expect(await screen.findByText(t.rateLimited(7))).toBeInTheDocument();
  });
});

describe("cold start (US-08)", () => {
  beforeEach(() => vi.useFakeTimers());

  it("waking appears after 3 s and hides once health answers", async () => {
    let answer!: (r: Response) => void;
    mockApi({ health: () => new Promise<Response>((r) => { answer = r; }) });
    render(<App />);
    await act(() => vi.advanceTimersByTimeAsync(2900));
    expect(screen.queryByText(t.waking)).not.toBeInTheDocument();
    await act(() => vi.advanceTimersByTimeAsync(200));
    expect(screen.getByText(t.waking)).toBeInTheDocument();
    await act(async () => answer(json({ status: "ok" })));
    await act(() => vi.advanceTimersByTimeAsync(0));
    expect(screen.queryByText(t.waking)).not.toBeInTheDocument();
  });

  it("after 60 s shows wakeFailed + retry, which checks health again", async () => {
    mockApi({ health: () => new Promise<Response>(() => {}) });
    render(<App />);
    await act(() => vi.advanceTimersByTimeAsync(60_500));
    expect(screen.getByText(t.wakeFailed)).toBeInTheDocument();
    mockApi({}); // health answers from now on
    await act(async () => fireEvent.click(screen.getByRole("button", { name: t.retry })));
    await act(() => vi.advanceTimersByTimeAsync(0));
    expect(healthCalls).toBeGreaterThan(0);
    expect(screen.queryByText(t.wakeFailed)).not.toBeInTheDocument();
  });
});
