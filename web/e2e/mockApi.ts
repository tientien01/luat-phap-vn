// Mocked API for CI (plan M8 A5): active when E2E_BASE_URL is unset or E2E_MOCK=1,
// so e2e makes no Azure/network calls; set E2E_BASE_URL alone to hit a real site.
import { type Page, test as base } from "@playwright/test";
import fine from "../src/fixtures/ask-fine.json" with { type: "json" };

export const mocked = !process.env.E2E_BASE_URL || process.env.E2E_MOCK === "1";
export type SseEvent = [event: string, data: unknown];

const sse = ([event, data]: SseEvent) => `event: ${event}\ndata: ${JSON.stringify(data)}\n\n`;

export const test = base.extend({
  page: async ({ page }, provide) => {
    if (mocked) {
      await page.route("**/api/health", (r) => r.fulfill({ json: { status: "ok" } }));
      await page.route("**/api/feedback", (r) => r.fulfill({ status: 204 }));
      await page.route("**/api/ask", (r) =>
        r.fulfill({
          contentType: "text/event-stream",
          body: sse(["token", { text: fine.answer }]) + sse(["done", fine]),
        }),
      );
    }
    await provide(page);
  },
});

/** Answers every ask with `events`, one at a time: `next()` lets one more
 * through, so a test sees the state between two events. `route.fulfill` sends
 * a body at once, so the page's own fetch is replaced. Call before `goto`. */
export async function pausedAnswer(page: Page, events: SseEvent[]) {
  await page.addInitScript((chunks: string[]) => {
    const w = window as unknown as { asks: number; nextEvent: () => void };
    const real = window.fetch.bind(window);
    w.asks = 0;
    window.fetch = async (input, init) => {
      if (!String(input).endsWith("/api/ask")) return real(input, init);
      w.asks++;
      let sent = 0;
      const body = new ReadableStream<Uint8Array>({
        start(c) {
          w.nextEvent = () => {
            c.enqueue(new TextEncoder().encode(chunks[sent++]));
            if (sent === chunks.length) c.close();
          };
        },
      });
      return new Response(body, { status: 200, headers: { "content-type": "text/event-stream" } });
    };
  }, events.map(sse));
  return {
    next: async (n = 1) => {
      for (let i = 0; i < n; i++) await page.evaluate(() => (window as unknown as { nextEvent: () => void }).nextEvent());
    },
    all: async () => {
      for (let i = 0; i < events.length; i++) await page.evaluate(() => (window as unknown as { nextEvent: () => void }).nextEvent());
    },
    asks: () => page.evaluate(() => (window as unknown as { asks: number }).asks),
  };
}
export { expect } from "@playwright/test";
