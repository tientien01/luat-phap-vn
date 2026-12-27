// Source: SPEC §10, §17.6, US-10 AC1-AC4; plan m9a "Step 7 detail" (7f).
import { act, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "./App";
import { HISTORY_KEY } from "./lib/history";
import { t } from "./strings";

const enc = new TextEncoder();
const sse = (event: string, data: unknown) => enc.encode(`event: ${event}\ndata: ${JSON.stringify(data)}\n\n`);

const D168 = "168/2024/NĐ-CP";
const D100 = "100/2019/NĐ-CP";
const row = (doc: string, unit: string, extra: Record<string, unknown> = {}) => ({
  result_id: `viol:${doc}#${unit}`, provision_id: `${doc}#${unit}`, citation: "", name: null,
  behavior_text: "Hành vi trong nghị định", vehicle_type: "motorbike", fine_min: 800_000, fine_max: 1_000_000,
  points: 4, suspension_min_months: null, suspension_max_months: null, valid_from: "2025-01-01", valid_to: null, ...extra,
});
const source = (r: { provision_id: string; valid_from: string; valid_to: unknown }) => ({
  provision_id: r.provision_id, document_title: "Nghị định", path: `nguồn ${r.provision_id}`, content: "Nguyên văn",
  valid_from: r.valid_from, valid_to: r.valid_to,
});
type R = ReturnType<typeof row>;
const agent = (summary: string, rows: R[], extra: Record<string, unknown> = {}) => ({
  answer: `${summary}\n\n- dòng do máy chủ viết thêm`, summary, rows, total: null, route: "agent", structured: null,
  as_of_used: "2026-12-25", as_of_until: null, intent: "multi_violation", confidence: "high", trace_id: "t1",
  citations: rows.map(source), steps: [{ tool: "resolve_date", args: {}, status: "ok", ms: 5 }], ...extra,
});

let stream!: ReadableStreamDefaultController<Uint8Array>;
beforeEach(() => {
  localStorage.clear();
  vi.stubGlobal("fetch", vi.fn(async (url: string) =>
    String(url).endsWith("/api/health")
      ? Response.json({ status: "ok" })
      : new Response(new ReadableStream<Uint8Array>({ start: (c) => { stream = c; } })),
  ));
});
afterEach(() => vi.unstubAllGlobals());

const send = (event: string, data: unknown) => act(async () => stream.enqueue(sse(event, data)));
async function ask() {
  render(<App />);
  const user = userEvent.setup();
  await user.type(screen.getByRole("textbox", { name: t.questionLabel }), "câu hỏi nhiều lỗi{Enter}");
  return user;
}
async function answer(response: unknown) {
  const user = await ask();
  await send("done", response);
  return user;
}
const texts = (cells: HTMLElement[]) => cells.map((c) => c.textContent?.trim());

describe("several violations: a table (US-10 AC1, AC2)", () => {
  const rows = [
    row(D168, "D7.K7.c", { name: "Vượt đèn đỏ", fine_min: 4_000_000, fine_max: 6_000_000 }),
    row(D168, "D7.K2.h", { name: "Không đội mũ", fine_min: 400_000, fine_max: 600_000, points: null }),
  ];
  const total = { fine_min: 4_400_000, fine_max: 6_600_000, points: 4 };

  it("one row each with its source, a total row, and prose that is not repeated", async () => {
    const user = await answer(agent("Tổng cộng bạn bị phạt từ 4.400.000 đồng đến 6.600.000 đồng.", rows, { total }));
    const table = await screen.findByRole("table");
    const [head, first, second, foot] = within(table).getAllByRole("row");
    expect(texts(within(head).getAllByRole("columnheader"))).toEqual([t.behavior, t.fine, t.points]);
    expect(first).toHaveTextContent("Vượt đèn đỏ 14.000.000 – 6.000.000 đ4");
    expect(texts(within(second).getAllByRole("cell"))).toEqual(["400.000 – 600.000 đ", t.none]);
    expect(texts(within(foot).getAllByRole("cell"))).toEqual(["4.400.000 – 6.600.000 đ", "4"]);
    expect(screen.queryByText(/dòng do máy chủ/)).not.toBeInTheDocument();

    const chip = within(second).getByRole("button", { name: t.citation(2) });
    await user.click(chip);
    expect(screen.getByRole("complementary", { name: t.sources })).toHaveTextContent(`nguồn ${D168}#D7.K2.h`);
    await user.keyboard("{Escape}");
    expect(chip).toHaveFocus();
  });

  it("a violation without a match: no total is shown (US-10 AC3)", async () => {
    await answer(agent("Lỗi thứ ba không có quy định.", rows));
    const foot = within(await screen.findByRole("table")).getAllByRole("row").at(-1)!;
    expect(foot).toHaveTextContent(t.noTotal);
    expect(foot).not.toHaveTextContent("4.400.000");
  });

  it("vehicle types that differ get a column and no total row: they are alternatives", async () => {
    await answer(agent("Mức phạt tùy loại xe.", [rows[0], row(D168, "D6.K9.b", { vehicle_type: "car" })]));
    const table = await screen.findByRole("table");
    expect(within(table).getByRole("columnheader", { name: t.vehicleCol })).toBeInTheDocument();
    expect(within(table).getByText(t.vehicle.car)).toBeInTheDocument();
    expect(within(table).queryByText(t.noTotal)).not.toBeInTheDocument();
  });

  it("licence suspension has a column only when a row has one; no short name falls back to the record", async () => {
    await answer(agent("x", [rows[0], row(D168, "D7.K9.d", { suspension_min_months: 22, suspension_max_months: 24 })]));
    const table = await screen.findByRole("table");
    expect(within(table).getByRole("columnheader", { name: t.suspension })).toBeInTheDocument();
    expect(within(table).getByText("22 – 24 tháng")).toBeInTheDocument();
    expect(within(table).getByText("Hành vi trong nghị định")).toBeInTheDocument();
  });

  it("other sanctions: a line under the table names the source, which shows them verbatim (US-10 AC1)", async () => {
    const taken = "Thực hiện hành vi quy định tại điểm b khoản 9 Điều này bị tịch thu phương tiện.";
    const user = await answer(agent("x", [rows[0], row(D168, "D7.K9.b", { other_penalties: [taken, taken] })]));
    const line = await screen.findByText(t.otherPenalties);
    expect(texts(within(line).getAllByRole("button"))).toEqual(["2"]);
    await user.click(within(line).getByRole("button", { name: t.citation(2) }));
    const panel = screen.getByRole("complementary", { name: t.sources });
    expect(within(panel).getByRole("heading", { name: t.otherPenaltiesHeading })).toBeInTheDocument();
    expect(within(panel).getAllByText(taken)).toHaveLength(1);
    await user.click(within(panel).getByRole("button", { name: /D7\.K7\.c/ }));
    expect(panel).not.toHaveTextContent(taken);
  });

  it("no other sanction, or an answer saved without the field: no line", async () => {
    await answer(agent("x", [rows[0], row(D168, "D7.K2.h", { other_penalties: [] })]));
    await screen.findByRole("table");
    expect(screen.queryByText(t.otherPenalties)).not.toBeInTheDocument();
  });

  it("one violation is prose only", async () => {
    await answer(agent("Bạn bị phạt từ 4.000.000 đồng đến 6.000.000 đồng.", [rows[0]]));
    expect(await screen.findByRole("button", { name: t.citation(1) })).toBeInTheDocument();
    expect(screen.queryByRole("table")).not.toBeInTheDocument();
  });
});

it("periods: a list, oldest first, unchanged ones marked (US-03 AC1, AC2)", async () => {
  const old = row(D100, "D6.K4.e", { valid_from: "2020-01-01", valid_to: "2022-01-01", points: null });
  const mid = row(D100, "D6.K4.đ", { valid_from: "2022-01-01", valid_to: "2025-01-01", points: null });
  const now = row(D168, "D7.K7.c", { fine_min: 4_000_000, fine_max: 6_000_000 });
  await answer(agent("Mức phạt đã tăng.", [now, old, mid], { intent: "compare_over_time" }));
  const items = within(await screen.findByRole("list", { name: t.periods })).getAllByRole("listitem");
  expect(items).toHaveLength(3);
  expect(items[0]).toHaveTextContent(`Nghị định ${D100}, từ 01/01/2020 đến trước 01/01/2022: 800.000 – 1.000.000 đ`);
  expect(items[0]).not.toHaveTextContent(t.unchanged);
  expect(items[1]).toHaveTextContent(t.unchanged);
  expect(items[2]).toHaveTextContent("từ 01/01/2025 đến nay: 4.000.000 – 6.000.000 đ, trừ 4 điểm");
  expect(within(items[2]).getByRole("button", { name: t.citation(1) })).toBeInTheDocument();
  expect(screen.queryByRole("table")).not.toBeInTheDocument();
});

it("periods of one provision: each opens the source of its own period (US-10 AC2)", async () => {
  const user = await answer(agent("Mức phạt đã tăng từ ngày 01/01/2022.", [
    row(D100, "D5.K1.a", { fine_min: 200_000, fine_max: 400_000, valid_from: "2020-01-01", valid_to: "2022-01-01" }),
    row(D100, "D5.K1.a", { fine_min: 300_000, fine_max: 400_000, valid_from: "2022-01-01", valid_to: "2025-01-01" }),
  ]));
  const items = within(await screen.findByRole("list", { name: t.periods })).getAllByRole("listitem");
  await user.click(within(items[1]).getByRole("button", { name: t.citation(2) }));
  expect(screen.getByText(t.validUntil("01/01/2022", "01/01/2025"))).toBeInTheDocument();
});

it("periods of two vehicle types: one timeline each, named, compared within itself", async () => {
  const old = { valid_from: "2020-01-01", valid_to: "2025-01-01" };
  await answer(agent("Mức phạt đã tăng từ ngày 01/01/2025.", [
    row(D100, "D5.K1.a", { ...old, vehicle_type: "car", fine_min: 800_000 }),
    row(D100, "D6.K1.a", { ...old, fine_min: 400_000 }),
    row(D168, "D6.K1.a", { vehicle_type: "car", fine_min: 900_000 }),
    row(D168, "D7.K1.a", { fine_min: 400_000 }),
  ]));
  const items = texts(within(await screen.findByRole("list", { name: t.periods })).getAllByRole("listitem"));
  const [car, bike] = [t.vehicle.car, t.vehicle.motorbike];
  expect(items.map((x) => x!.split(":")[0])).toEqual([car, car, bike, bike]);
  expect(items.map((x) => x!.includes(t.unchanged))).toEqual([false, false, false, true]);
});

describe("steps (SPEC §17.6)", () => {
  it("one changing line while it runs, then a closed list that opens", async () => {
    const user = await ask();
    const line = await screen.findByTestId("running-step");
    expect(line).toHaveTextContent(t.loading);
    await send("step_start", { index: 1, tool: "lookup_violation", args: { behaviors: ["vượt đèn đỏ", "không đội mũ"] } });
    expect(line).toHaveTextContent("Đang tra 2 lỗi: vượt đèn đỏ; không đội mũ…");
    expect(screen.getAllByRole("status").map((x) => x.textContent)).toContain("Tra 2 lỗi");
    await send("step_end", { index: 1, tool: "lookup_violation", status: "ok", ms: 9 });
    expect(line).toHaveTextContent(t.step.writing);
    await send("token", { text: "cả câu trả lời" }); // the text comes at once: no half-built answer
    expect(screen.queryByText("cả câu trả lời")).not.toBeInTheDocument();

    const steps = [
      { tool: "lookup_violation", args: { behaviors: ["vượt đèn đỏ"] }, status: "not_found", ms: 9 },
      { tool: "get_provision", args: { ref: `${D168}#D7.K7.c` }, status: "ok", ms: 3 },
    ];
    await send("done", agent("Bạn bị phạt.", [row(D168, "D7.K7.c")], { steps }));
    expect(screen.queryByTestId("running-step")).not.toBeInTheDocument();
    const toggle = screen.getByRole("button", { name: /^Đã tra cứu 3 bước trong \d+ giây$/ });
    expect(toggle).toHaveAttribute("aria-expanded", "false");
    expect(screen.getByText(t.step.checked(1))).not.toBeVisible();
    expect(screen.getByRole("textbox", { name: t.questionLabel })).toHaveFocus();
    await user.click(toggle);
    const items = within(document.getElementById(toggle.getAttribute("aria-controls")!)!).getAllByRole("listitem");
    expect(texts(items)).toEqual([
      "Tra lỗi vượt đèn đỏ (không tìm thấy)",
      `Xem điểm c khoản 7 Điều 7 Nghị định ${D168}`,
      t.step.checked(1),
    ]);
    expect(screen.getAllByRole("status").map((x) => x.textContent)).toContain(t.announce.done);
  });

  it("a fallback answer keeps its note, its steps and claims no check (US-10 AC4)", async () => {
    const note = "Câu hỏi này khá phức tạp nên hệ thống trả lời theo cách rút gọn.";
    const response = agent(`${note}\n\nPhạt tiền.`, [row(D168, "D7.K7.c")], { route: "fallback", rows: [] });
    const user = await answer({ ...response, answer: response.summary });
    expect(await screen.findByText(note)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /^Đã tra cứu 1 bước/ }));
    expect(screen.queryByText(t.step.checked(1))).not.toBeInTheDocument();
  });

  it("a fast answer shows no steps line", async () => {
    await answer({ ...agent("Phạt tiền.", []), route: undefined, steps: undefined });
    await screen.findByText(/Phạt tiền\./);
    expect(screen.queryByText(/Đã tra cứu/)).not.toBeInTheDocument();
  });
});

it("another tab's conversations are taken over, not overwritten (SPEC §10)", async () => {
  await answer(agent("Câu trả lời của tab này.", []));
  await screen.findByText("Câu trả lời của tab này.");
  const mine = JSON.parse(localStorage.getItem(HISTORY_KEY)!);
  const both = JSON.stringify([{ ...mine[0], id: "khac", name: "Từ tab khác" }, ...mine]);
  localStorage.setItem(HISTORY_KEY, both);
  act(() => void window.dispatchEvent(new StorageEvent("storage", { key: HISTORY_KEY })));
  expect(screen.getByRole("button", { name: "Từ tab khác" })).toBeInTheDocument();
  expect(localStorage.getItem(HISTORY_KEY)).toBe(both);
});

describe("fast answers with one fine per vehicle type", () => {
  const car = { ...row(D168, "D6.K9.b"), vehicle_type: "car", fine_min: 18_000_000, fine_max: 20_000_000, points_deducted: 4 };
  const bike = { ...row(D168, "D7.K7.c"), fine_min: 4_000_000, fine_max: 6_000_000, points_deducted: 4 };
  const cites = [source(car), source(bike)];
  const text = (last: string) =>
    `Mức phạt tùy loại xe.\n- Xe ô tô: từ 18.000.000 đồng đến 20.000.000 đồng, theo ${cites[0].path}.\n- ${last}, theo ${cites[1].path}.`;
  const fast = (a: string) => ({
    ...agent("", []), route: undefined, summary: undefined, steps: undefined, answer: a, citations: cites, structured: [bike, car],
  });

  it("the table takes the place of bullets that say the same", async () => {
    await answer(fast(text("Xe máy: từ 4.000.000 đồng đến 6.000.000 đồng")));
    const table = await screen.findByRole("table");
    expect(within(table).getAllByRole("rowheader").map((x) => x.textContent?.trim())).toEqual([
      `${t.vehicle.car} 1`,
      `${t.vehicle.motorbike} 2`,
    ]);
    expect(screen.queryByText(/Xe máy: từ/)).not.toBeInTheDocument();
  });

  it.each([
    "Xe máy không đội mũ: từ 4.000.000 đồng đến 6.000.000 đồng",
    "Xe máy: từ 4.000.000 đồng đến 6.000.000 đồng, trừ 10 điểm nếu gây tai nạn",
    "Xe máy: từ 4.000.000 đồng đến 6.000.000 đồng\n  và bị tịch thu phương tiện",
  ])("a behavior or a condition is never lost in a table: %s", async (last) => {
    await answer(fast(text(last)));
    await screen.findByText(/Mức phạt tùy loại xe/);
    expect(screen.queryByRole("table")).not.toBeInTheDocument();
  });

  it("bullets that say something else stay", async () => {
    await answer(fast(text("Xe máy: từ 4.000.000 đồng đến 6.000.000 đồng, gây tai nạn thì 10.000.000 đồng")));
    expect(await screen.findByText(/gây tai nạn/)).toBeInTheDocument();
    expect(screen.queryByRole("table")).not.toBeInTheDocument();
  });
});
