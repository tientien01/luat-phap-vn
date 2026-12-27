// Source: user decision 2026-12-08 (plan m7-benchmark-release.md, "Applied as of" label),
// docs/product/api-ui.md. Fixture is a real API answer with as_of_until added.
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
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
beforeEach(() => localStorage.clear());
afterEach(() => vi.unstubAllGlobals());

// SPEC v0.35 (user, 2026-12-25): no date line; an answer about another time says so in its prose
it.each([undefined, "2026-12-02"])("shows no applied-date line (as_of_until %s)", async (until) => {
  mockAsk({ ...fine, as_of_used: "2009-07-01", as_of_until: until });
  render(<App />);
  await ask();
  await screen.findByRole("button", { name: t.citation(1) });
  expect(screen.queryByText(/Áp dụng/)).not.toBeInTheDocument();
  expect(screen.queryByText(/01\/07\/2009/)).not.toBeInTheDocument();
});
