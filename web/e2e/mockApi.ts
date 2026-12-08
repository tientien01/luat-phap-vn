// Mocked API for CI (plan M8 A5): active when E2E_BASE_URL is unset or E2E_MOCK=1,
// so e2e makes no Azure/network calls; set E2E_BASE_URL alone to hit a real site.
import { test as base } from "@playwright/test";
import fine from "../src/fixtures/ask-fine.json" with { type: "json" };

export const mocked = !process.env.E2E_BASE_URL || process.env.E2E_MOCK === "1";

const sse = (event: string, data: unknown) => `event: ${event}\ndata: ${JSON.stringify(data)}\n\n`;

export const test = base.extend({
  page: async ({ page }, provide) => {
    if (mocked) {
      await page.route("**/api/health", (r) => r.fulfill({ json: { status: "ok" } }));
      await page.route("**/api/feedback", (r) => r.fulfill({ status: 204 }));
      await page.route("**/api/ask", (r) =>
        r.fulfill({
          contentType: "text/event-stream",
          body: sse("token", { text: fine.answer }) + sse("done", fine),
        }),
      );
    }
    await provide(page);
  },
});
export { expect } from "@playwright/test";
