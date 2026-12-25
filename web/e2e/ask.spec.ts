// Source: US-06 AC1 + AC3 (mocked API by default; real API via E2E_BASE_URL, cold start up to 90 s).
import { expect, test } from "./mockApi";
import { t } from "../src/strings";

test("ask, open a citation, see verbatim source", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("textbox", { name: t.questionLabel }).fill("Xe máy vượt đèn đỏ bị phạt bao nhiêu?");
  await page.keyboard.press("Enter");

  const chip = page.getByRole("button", { name: /^Nguồn \d+$/ }).first();
  await expect(chip).toBeVisible({ timeout: 90_000 });
  await chip.click();

  const panel = page.getByRole("complementary", { name: t.sources });
  await expect(panel).toBeVisible();
  await expect(panel).toContainText("Nghị định");
  await expect(panel).toContainText(/Điều \d+/); // path
  await expect(panel).toContainText(/(Đang có hiệu lực|Hết hiệu lực)/); // validity line
  expect(((await panel.innerText()).trim()).length).toBeGreaterThan(50);

  await expect(page.getByText(t.disclaimer)).toBeVisible();
});
