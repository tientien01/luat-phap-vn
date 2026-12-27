// Source: SPEC §10, §17.6, US-10; plan m9a 7h. Events are recorded real answers
// (src/fixtures/agent-*.json); "edited" ones are changed copies, said in each test.
import AxeBuilder from "@axe-core/playwright";
import type { Page } from "@playwright/test";
import comparison from "../src/fixtures/agent-comparison.json" with { type: "json" };
import several from "../src/fixtures/agent-several.json" with { type: "json" };
import { t } from "../src/strings";
import { expect, mocked, pausedAnswer, type SseEvent, test } from "./mockApi";

test.skip(!mocked, "needs the mocked API");

type Recorded = { question: string; events: SseEvent[] };
const SEVERAL = several as unknown as Recorded;
const COMPARISON = comparison as unknown as Recorded;
const done = (r: Recorded) => r.events.at(-1)![1] as Record<string, unknown> & { rows: unknown[]; summary: string };
const edited = (r: Recorded, change: Record<string, unknown>): SseEvent[] => [["done", { ...done(r), ...change }]];

const box = (page: Page) => page.getByRole("textbox", { name: t.questionLabel });
const table = (page: Page) => page.getByRole("table");
const toggle = (page: Page) => page.getByRole("button", { name: /^Đã tra cứu \d+ bước/ });

async function ask(page: Page, question: string) {
  await box(page).fill(question);
  await page.keyboard.press("Enter");
}
async function answered(page: Page, r: Recorded, events = r.events) {
  const api = await pausedAnswer(page, events);
  await page.goto("/");
  await ask(page, r.question);
  await api.all();
  return api;
}
async function serious(page: Page) {
  const r = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"]).analyze();
  return r.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
}

test("several violations: running line, then the closed steps list, focus stays", async ({ page }) => {
  const api = await pausedAnswer(page, SEVERAL.events);
  await page.goto("/");
  await ask(page, SEVERAL.question);
  const line = page.getByTestId("running-step");
  await expect(line).toHaveText(t.loading);
  await expect(box(page)).toBeFocused();

  const lookup = SEVERAL.events.findIndex(
    ([e, d]) => e === "step_start" && (d as { tool: string }).tool === "lookup_violation",
  );
  await api.next(lookup + 1);
  await expect(line).toContainText(/^Đang tra /);
  await api.next(SEVERAL.events.length - lookup - 1);

  await expect(line).toBeHidden();
  await expect(table(page)).toBeVisible();
  await expect(box(page)).toBeFocused();
  await expect(toggle(page)).toHaveAttribute("aria-expanded", "false");
  await toggle(page).click();
  await expect(page.getByText(/^Đối chiếu câu trả lời với \d+ căn cứ$/)).toBeVisible();
});

test("a table row opens its source; one row per violation and a total", async ({ page }) => {
  await answered(page, SEVERAL);
  await expect(table(page).getByRole("rowheader")).toHaveCount(done(SEVERAL).rows.length + 1);
  await expect(table(page).getByRole("rowheader", { name: t.total })).toBeVisible();
  const chip = table(page).getByRole("button", { name: /^Nguồn/ }).last();
  await chip.click();
  const panel = page.getByRole("complementary", { name: t.sources });
  await expect(panel).toContainText(/Điều \d+/);
  await page.keyboard.press("Escape");
  await expect(chip).toBeFocused();
});

test("a comparison is a list of periods", async ({ page }) => {
  await answered(page, COMPARISON);
  const items = page.getByRole("list", { name: t.periods }).getByRole("listitem");
  await expect(items).toHaveCount(done(COMPARISON).rows.length);
  await expect(items.last()).toContainText("đến nay");
  await expect(table(page)).toHaveCount(0);
});

test("a violation without a match shows no total (edited: total removed)", async ({ page }) => {
  const summary = "Hai lỗi đầu có mức phạt dưới đây; lỗi còn lại không có quy định phù hợp.";
  await answered(page, SEVERAL, edited(SEVERAL, { summary, total: null }));
  await expect(page.getByText(summary)).toBeVisible();
  await expect(table(page)).toContainText(t.noTotal);
});

test("a fallback shows its note and no check line (edited copy)", async ({ page }) => {
  const summary = "Câu hỏi này khá phức tạp nên hệ thống trả lời theo cách rút gọn.\n\nPhạt tiền.";
  await answered(page, SEVERAL, edited(SEVERAL, { route: "fallback", summary, answer: summary, rows: [], total: null }));
  await expect(page.getByText(/trả lời theo cách rút gọn/)).toBeVisible();
  await toggle(page).click();
  await expect(page.getByText(/^Đối chiếu câu trả lời/)).toHaveCount(0);
});

test("a conversation survives a reload, reopens without a request, renames and deletes", async ({ page }) => {
  await answered(page, SEVERAL);
  await expect(table(page)).toBeVisible();
  await page.reload();
  await expect(page.getByRole("heading", { name: t.greeting })).toBeVisible();
  const recent = page.getByRole("navigation", { name: t.recent });
  const item = recent.getByRole("listitem");
  await item.getByRole("button").first().click();
  await expect(table(page)).toBeVisible();
  expect(await page.evaluate(() => (window as unknown as { asks: number }).asks)).toBe(0);

  await item.hover();
  await item.getByRole("button", { name: /^Đổi tên/ }).click();
  await page.getByRole("textbox", { name: t.renameLabel }).fill("Tên mới của tôi");
  await page.keyboard.press("Enter");
  await expect(page.getByRole("heading", { level: 1, name: "Tên mới của tôi" })).toBeVisible();

  await item.hover();
  await item.getByRole("button", { name: /^Xóa/ }).click();
  await item.getByRole("button", { name: t.removeYes }).click();
  await expect(recent).toHaveCount(0);
  await expect(page.getByRole("heading", { name: t.greeting })).toBeVisible();
});

test("the sidebar and the question box stay while a long thread scrolls", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 600 });
  const answer = Array.from({ length: 40 }, (_, i) => `Đoạn ${i + 1}.`).join("\n\n");
  await answered(page, SEVERAL, edited(SEVERAL, { summary: answer, rows: [], total: null, citations: [] }));
  await page.getByText("Đoạn 1.", { exact: true }).scrollIntoViewIfNeeded();
  const newChat = page.getByRole("button", { name: t.newChat });
  const before = await newChat.boundingBox();
  await page.getByText("Đoạn 40.", { exact: true }).scrollIntoViewIfNeeded();
  await expect(page.getByText("Đoạn 1.", { exact: true })).not.toBeInViewport();
  expect(await newChat.boundingBox()).toEqual(before);
  await expect(box(page)).toBeInViewport();
  expect(await page.evaluate(() => document.scrollingElement!.scrollTop)).toBe(0);
});

test("a second question goes to the top, so its answer starts in view", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 600 });
  await answered(page, SEVERAL);
  await ask(page, "Câu hỏi thứ hai");
  const question = page.locator("article").nth(1).locator("p").first();
  await expect(question).toHaveText("Câu hỏi thứ hai");
  await expect.poll(async () => (await question.boundingBox())!.y).toBeLessThan(120);
  // the box shows one outline, its own border
  expect(await box(page).evaluate((e) => getComputedStyle(e).outlineStyle)).toBe("none");
});

test("the collapsed sidebar is a 64 px rail after a reload too", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: t.collapse }).click();
  await page.reload();
  expect((await page.locator("#sidebar").boundingBox())!.width).toBe(64);
});

test("keyboard only: ask, steps, source, back", async ({ page }) => {
  const api = await pausedAnswer(page, SEVERAL.events);
  await page.goto("/");
  const tabTo = async (target: ReturnType<Page["getByRole"]>, key = "Tab") => {
    for (let i = 0; i < 40; i++) {
      if (await target.evaluate((el) => el === document.activeElement)) return;
      await page.keyboard.press(key);
    }
    throw new Error("never focused");
  };
  await tabTo(box(page));
  await page.keyboard.type(SEVERAL.question);
  await page.keyboard.press("Enter");
  await api.all();
  await expect(table(page)).toBeVisible();
  await tabTo(toggle(page), "Shift+Tab");
  await page.keyboard.press("Enter");
  await expect(toggle(page)).toHaveAttribute("aria-expanded", "true");
  const chip = table(page).getByRole("button", { name: /^Nguồn/ }).first();
  await tabTo(chip);
  await page.keyboard.press("Enter");
  await expect(page.getByRole("complementary", { name: t.sources })).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(chip).toBeFocused();
});

for (const [name, width, height] of [["desktop", 1280, 800], ["phone", 390, 844]] as const) {
  test(`axe and no sideways scroll: ${name}`, async ({ page }, info) => {
    await page.setViewportSize({ width, height });
    const shot = async (state: string) => {
      expect(await serious(page), state).toEqual([]);
      expect(await page.evaluate(() => document.documentElement.scrollWidth), state).toBeLessThanOrEqual(width);
      await page.screenshot({ path: info.outputPath(`${name}-${state}.png`) });
    };
    const api = await pausedAnswer(page, SEVERAL.events);
    await page.goto("/");
    await expect(page.getByRole("heading", { name: t.greeting })).toBeVisible();
    await shot("first");
    await ask(page, SEVERAL.question);
    await api.next(1);
    await shot("running");
    await api.next(SEVERAL.events.length - 1);
    await expect(table(page)).toBeVisible();
    await toggle(page).click();
    await shot("table");
    await table(page).getByRole("button", { name: /^Nguồn/ }).first().click();
    await shot("source");
  });
}

// the real record of điểm a khoản 9 Điều 7 Nghị định 168/2024, in place of the last row
const SWERVING = {
  "result_id": "viol:168/2024/NĐ-CP#D7.K9.a@2025-01-01:motorbike",
  "provision_id": "168/2024/NĐ-CP#D7.K9.a",
  "citation": "điểm a khoản 9 Điều 7 Nghị định 168/2024/NĐ-CP",
  "name": "Lạng lách, đánh võng",
  "behavior_text": "Điều khiển xe lạng lách, đánh võng trên đường bộ; sử dụng chân chống hoặc vật khác quệt xuống đường khi xe đang chạy;",
  "vehicle_type": "motorbike",
  "fine_min": 8000000,
  "fine_max": 10000000,
  "points": null,
  "suspension_min_months": 10,
  "suspension_max_months": 12,
  "other_penalties": [
    "Tịch thu phương tiện đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây: Tái phạm hành vi điều khiển xe lạng lách, đánh võng quy định tại điểm a khoản 9 Điều này."
  ],
  "valid_from": "2025-01-01",
  "valid_to": null
};
for (const [name, width, height] of [["desktop", 1280, 800], ["phone", 390, 844]] as const) {
  test(`other sanctions: a line under the table opens them word for word (${name}, edited copy)`, async ({ page }, info) => {
    await page.setViewportSize({ width, height });
    const response = done(SEVERAL);
    const old = response.rows.at(-1) as { provision_id: string };
    const citations = (response.citations as { provision_id: string }[]).map((c) =>
      c.provision_id === old.provision_id
        ? { ...c, provision_id: SWERVING.provision_id, path: SWERVING.citation, content: SWERVING.behavior_text }
        : c,
    );
    const rows = [...response.rows.slice(0, -1), SWERVING];
    await answered(page, SEVERAL, edited(SEVERAL, { rows, citations, total: null }));
    const line = page.getByText(t.otherPenalties);
    await expect(line.getByRole("button")).toHaveCount(1);
    await line.scrollIntoViewIfNeeded();
    await page.screenshot({ path: info.outputPath(`${name}-line.png`) });
    await line.getByRole("button").click();
    const panel = page.getByRole("complementary", { name: t.sources });
    for (const text of SWERVING.other_penalties) await expect(panel).toContainText(text);
    expect(await serious(page)).toEqual([]);
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
    await page.screenshot({ path: info.outputPath(`${name}-panel.png`) });
  });
}
