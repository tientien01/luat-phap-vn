// Records the README demo (plan M7 step 9); runs only with DEMO=1:
// DEMO=1 E2E_BASE_URL=<site> npx playwright test demo, then ffmpeg (README).
import { expect, test } from "@playwright/test";
import { t } from "../src/strings";

const QUESTION = "Mức phạt xe máy vượt đèn đỏ hiện nay và trước đây thay đổi thế nào?";

test.skip(!process.env.DEMO, "set DEMO=1 to record the demo video");
test.use({ viewport: { width: 1100, height: 720 }, video: { mode: "on", size: { width: 1100, height: 720 } } });

test("demo: a comparison question, its period and a source", async ({ page }) => {
  await page.goto("/");
  await page.getByLabel(t.questionLabel).pressSequentially(QUESTION, { delay: 40 });
  await page.getByRole("button", { name: t.send }).click();

  const chip = page.getByRole("button", { name: /^Nguồn \d+$/ }).first();
  await expect(chip).toBeVisible({ timeout: 90_000 });
  await expect(page.getByText(/^Áp dụng từ ngày/)).toBeVisible();
  await page.waitForTimeout(2500); // let the viewer read the answer
  await chip.click();
  await expect(page.getByRole("complementary", { name: t.sources })).toBeVisible();
  await page.waitForTimeout(3000);
});
