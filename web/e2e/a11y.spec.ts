// Source: US-06 AC1/AC3, DESIGN.md (WCAG 2.2 AA, keyboard-only flow).
import AxeBuilder from "@axe-core/playwright";
import type { Page } from "@playwright/test";
import { expect, test } from "./mockApi";
import { t } from "../src/strings";

const TAGS = ["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"];

async function serious(page: Page) {
  const r = await new AxeBuilder({ page }).withTags(TAGS).analyze();
  return r.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
}

async function tabUntil(page: Page, isTarget: () => Promise<boolean>, max = 40) {
  for (let i = 0; i < max; i++) {
    if (await isTarget()) return;
    await page.keyboard.press("Tab");
  }
  throw new Error("target never received focus via Tab");
}

test("axe: empty page has no serious/critical violations", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("textbox", { name: t.questionLabel })).toBeVisible();
  expect(await serious(page)).toEqual([]);
});

test("axe: page with open citation panel + keyboard-only flow", async ({ page }) => {
  await page.goto("/");
  const box = page.getByRole("textbox", { name: t.questionLabel });
  await tabUntil(page, () => box.evaluate((el) => el === document.activeElement));
  await page.keyboard.type("Xe máy vượt đèn đỏ bị phạt bao nhiêu?");
  await page.keyboard.press("Enter");

  const chip = page.getByRole("button", { name: /^Nguồn \d+$/ }).first();
  await expect(chip).toBeVisible({ timeout: 90_000 });
  await tabUntil(page, () => chip.evaluate((el) => el === document.activeElement));
  await page.keyboard.press("Enter");

  const panel = page.getByRole("complementary", { name: t.sources });
  await expect(panel).toBeVisible();
  expect(await serious(page)).toEqual([]);

  await page.keyboard.press("Escape");
  await expect(panel).toBeHidden();
  await expect(chip).toBeFocused();
});
