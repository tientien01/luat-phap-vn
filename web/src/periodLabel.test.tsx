// Source: user decision 2026-12-08 (plan m7-benchmark-release.md, "Applied as of" label),
// docs/product/api-ui.md. Fixture is a real API answer with as_of_until added.
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "./App";
import fine from "./fixtures/ask-fine.json";
import { t } from "./strings";

const enc = new TextEncoder();
function mockAsk(full: Record<string, unknown>) {
  const body = `event: done\ndata: ${JSON.stringify(full)}\n\n`;
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string) =>
      String(url).endsWith("/api/health")
        ? Response.json({ status: "ok" })
        : new Response(new ReadableStream({ start(c) { c.enqueue(enc.encode(body)); c.close(); } }), {
            status: 200,
            headers: { "content-type": "text/event-stream" },
          }),
    ),
  );
}
async function ask() {
  const user = userEvent.setup();
  await user.type(screen.getByRole("textbox", { name: t.questionLabel }), "câu hỏi");
  await user.click(screen.getByRole("button", { name: t.send }));
}
const has = (text: string) => (_: string, el: Element | null) => el?.textContent === text;

beforeEach(() => localStorage.clear());
afterEach(() => vi.unstubAllGlobals());

describe("applied-as-of label (decision 2026-12-08)", () => {
  it("shows the period label, not the single-date one, when as_of_until is set", async () => {
    mockAsk({ ...fine, as_of_used: "2009-07-01", as_of_until: "2026-12-02" });
    render(<App />);
    await ask();
    const label = "Áp dụng từ ngày 01/07/2009 đến ngày 02/12/2026";
    await waitFor(() => expect(screen.getByText(has(label))).toBeInTheDocument());
    expect(t.appliedPeriod("01/07/2009", "02/12/2026")).toBe(label);
    expect(screen.queryByText(has(t.appliedAsOf("01/07/2009")))).not.toBeInTheDocument();
  });

  it.each([null, undefined])("keeps the single-date label when as_of_until is %s", async (until) => {
    mockAsk({ ...fine, as_of_until: until });
    render(<App />);
    await ask();
    await waitFor(() => expect(screen.getByText(has(t.appliedAsOf("07/12/2026")))).toBeInTheDocument());
    expect(screen.queryByText(/Áp dụng từ ngày/)).not.toBeInTheDocument();
  });
});
