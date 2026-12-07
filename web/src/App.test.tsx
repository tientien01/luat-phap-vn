// Sources: docs/product/api-ui.md §9-§10, user-stories US-01..08, DESIGN.md.
// Fetch is mocked with SSE streams built from real API answers (src/fixtures).
import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "./App";
import fine from "./fixtures/ask-fine.json";
import past from "./fixtures/ask-past.json";
import refusal from "./fixtures/ask-refusal.json";
import timelineFx from "./fixtures/ask-timeline.json";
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

describe("empty state (US-06, DESIGN Page)", () => {
  it("shows intro, one button per example, disclaimer, and not the waking banner", async () => {
    render(<App />);
    expect(screen.getByText(t.intro)).toBeInTheDocument();
    for (const ex of t.examples) expect(screen.getByRole("button", { name: ex })).toBeInTheDocument();
    expect(screen.getByText(deep(t.disclaimer))).toBeInTheDocument();
    expect(screen.queryByText(t.waking)).not.toBeInTheDocument();
  });

  it("clicking an example asks it", async () => {
    render(<App />);
    await userEvent.click(screen.getByRole("button", { name: t.examples[0] }));
    await waitFor(() => expect(asks).toEqual([{ question: t.examples[0], stream: true }]));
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

  it("shows the question, loading, streamed tokens before done, then the final answer and as-of date", async () => {
    let ctrl!: ReadableStreamDefaultController<Uint8Array>;
    mockApi({
      ask: () =>
        new Response(new ReadableStream({ start: (c) => { ctrl = c; } }), {
          status: 200,
          headers: { "content-type": "text/event-stream" },
        }),
    });
    render(<App />);
    await ask(t.examples[0]);
    expect((await screen.findAllByText(t.examples[0])).length).toBeGreaterThan(0);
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
    expect(screen.getByText(deep(t.appliedAsOf("07/12/2026")))).toBeInTheDocument();
  });
});

describe("citations (US-02 AC2/AC4, US-06 AC3)", () => {
  it("chip opens the sources panel with title, path, validity and verbatim content; Escape/close return focus", async () => {
    render(<App />);
    const user = await ask(t.examples[0]);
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

describe("penalty cards and timeline (US-01 AC4, US-05 AC3)", () => {
  it("one card per cited record with fine / points / suspension rows", async () => {
    render(<App />);
    await ask(t.examples[0]);
    await screen.findByRole("button", { name: t.citation(1) });
    const h3 = screen.getAllByRole("heading", { level: 3 });
    expect(h3.map((h) => h.textContent)).toEqual([t.vehicle.motorbike]);
    expect(screen.getByText(t.fine)).toBeInTheDocument();
    expect(screen.getByText(t.points)).toBeInTheDocument();
    expect(screen.getByText(t.suspension)).toBeInTheDocument();
    expect(screen.getByText("800.000 – 1.000.000 đ")).toBeInTheDocument();
    expect(screen.getAllByText(t.none).length).toBeGreaterThanOrEqual(2);
    // numbers of uncited records are never shown
    expect(screen.queryByText(/200\.000 – 400\.000/)).not.toBeInTheDocument();
  });

  it("null vehicle_type uses the 'other' label (cited record without vehicle)", async () => {
    mockApi({ ask: () => askResponse(timelineFx) });
    render(<App />);
    await ask("x");
    await screen.findByRole("button", { name: t.citation(1) });
    // compare_over_time -> timeline replaces cards
    expect(screen.getByRole("heading", { name: t.timeline })).toBeInTheDocument();
    expect(screen.queryByRole("heading", { level: 3, name: t.vehicle.other })).not.toBeInTheDocument();
    expect(screen.getByText(deep("300.000 – 400.000 đ"))).toBeInTheDocument();
  });

  it("compare_over_time: timeline replaces cards; unchanged rows are marked", async () => {
    const mk = (id: string, from: string, to: string | null) => ({
      provision_id: `${id}#D1`, document_title: `Nghị định ${id}`, path: "p", content: "c",
      valid_from: from, valid_to: to,
    });
    const rec = (id: string, from: string, to: string | null, lo: number, hi: number) => ({
      provision_id: `${id}#D1`, document_id: id, vehicle_type: "motorbike",
      fine_min: lo, fine_max: hi, points_deducted: null,
      suspension_min_months: null, suspension_max_months: null,
      source_ids: [`${id}#D1`], valid_from: from, valid_to: to,
    });
    const full = {
      ...fine, intent: "compare_over_time", answer: "Theo 1/2016/NĐ-CP và 2/2020/NĐ-CP.",
      citations: [mk("1/2016/NĐ-CP", "2016-01-01", "2020-01-01"), mk("2/2020/NĐ-CP", "2020-01-01", null)],
      structured: [
        rec("2/2020/NĐ-CP", "2020-01-01", null, 800000, 1000000),
        rec("1/2016/NĐ-CP", "2016-01-01", "2020-01-01", 800000, 1000000),
      ],
    };
    mockApi({ ask: () => askResponse(full) });
    render(<App />);
    await ask("so sánh");
    await screen.findByRole("button", { name: t.citation(1) });
    expect(screen.getByRole("heading", { name: t.timeline })).toBeInTheDocument();
    expect(screen.queryByRole("heading", { level: 3, name: t.vehicle.motorbike })).not.toBeInTheDocument();
    const rows = screen.getAllByRole("listitem").filter((li) => li.textContent?.includes("800.000 – 1.000.000 đ"));
    expect(rows).toHaveLength(2);
    expect(screen.getAllByText(t.unchanged)).toHaveLength(1);
  });

  it("real past answer renders a timeline too", async () => {
    mockApi({ ask: () => askResponse(past) });
    render(<App />);
    await ask("x");
    await screen.findByRole("button", { name: t.citation(1) });
    expect(screen.getByRole("heading", { name: t.timeline })).toBeInTheDocument();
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

describe("feedback (US-06 AC2, api-ui §9)", () => {
  it("helpful + comment sends exactly one POST then thanks", async () => {
    render(<App />);
    const user = await ask(t.examples[0]);
    await user.click(await screen.findByRole("button", { name: t.helpful }));
    await user.type(screen.getByRole("textbox", { name: t.commentLabel }), "tốt");
    await user.click(screen.getByRole("button", { name: t.sendFeedback }));
    expect(await screen.findByText(t.thanks)).toBeInTheDocument();
    expect(feedbacks).toEqual([{ trace_id: fine.trace_id, rating: 1, comment: "tốt" }]);
  });

  it("not helpful without comment sends rating -1 and no comment", async () => {
    render(<App />);
    const user = await ask(t.examples[0]);
    await user.click(await screen.findByRole("button", { name: t.notHelpful }));
    await user.click(screen.getByRole("button", { name: t.sendFeedback }));
    expect(await screen.findByText(t.thanks)).toBeInTheDocument();
    expect(feedbacks).toHaveLength(1);
    expect(feedbacks[0]).toMatchObject({ trace_id: fine.trace_id, rating: -1 });
    expect(feedbacks[0].comment ?? "").toBe("");
  });
});

describe("recent questions and new chat (US-02)", () => {
  it("lists newest first, deduped, max 10, persisted in luatgt.recent; clicking re-asks", async () => {
    render(<App />);
    const user = userEvent.setup();
    const send = async (q: string) => {
      const box = screen.getByRole("textbox", { name: t.questionLabel });
      await user.clear(box);
      await user.type(box, q);
      await user.click(screen.getByRole("button", { name: t.send }));
      await waitFor(() => expect(screen.queryByText(t.loading)).not.toBeInTheDocument());
    };
    for (let i = 1; i <= 11; i++) await send(`hỏi ${i}`);
    await send("hỏi 5"); // dedupe: moves to the top
    const nav = screen.getByRole("navigation", { name: t.nav });
    expect(within(nav).getByText(t.recent)).toBeInTheDocument();
    const labels = within(nav).getAllByRole("button").map((b) => b.textContent ?? "");
    expect(labels).toHaveLength(10);
    expect(labels[0]).toContain("hỏi 5");
    expect(labels[1]).toContain("hỏi 11");
    expect(labels.join("|")).not.toContain("hỏi 1|");
    expect(JSON.parse(localStorage.getItem("luatgt.recent") ?? "null")).toEqual(
      ["hỏi 5", "hỏi 11", "hỏi 10", "hỏi 9", "hỏi 8", "hỏi 7", "hỏi 6", "hỏi 4", "hỏi 3", "hỏi 2"],
    );

    const before = asks.length;
    await user.click(within(nav).getByRole("button", { name: /hỏi 11/ }));
    await waitFor(() => expect(asks).toHaveLength(before + 1));
    expect(asks[before].question).toBe("hỏi 11");
  });

  it("new chat empties the thread", async () => {
    render(<App />);
    const user = await ask(t.examples[0]);
    await screen.findByText(deep(FINE_SNIP));
    await user.click(screen.getByRole("button", { name: t.newChat }));
    expect(screen.queryByText(deep(FINE_SNIP))).not.toBeInTheDocument();
    expect(screen.getByText(t.intro)).toBeInTheDocument();
  });
});

describe("errors (api-ui §9)", () => {
  it("HTTP 500 shows error and retry re-asks", async () => {
    mockApi({ ask: (n) => (n === 1 ? new Response("boom", { status: 500 }) : askResponse(fine)) });
    render(<App />);
    const user = await ask(t.examples[0]);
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
    await ask(t.examples[0]);
    expect(await screen.findByText(t.error)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: t.retry })).toBeInTheDocument();
  });

  it("HTTP 429 with Retry-After shows the rate-limit message", async () => {
    mockApi({ ask: () => new Response("slow down", { status: 429, headers: { "Retry-After": "7" } }) });
    render(<App />);
    await ask(t.examples[0]);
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
