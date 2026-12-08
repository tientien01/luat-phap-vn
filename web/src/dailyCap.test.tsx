// Source: plan m8-rule-sanction-and-backlog.md A4 (user decision 2026-12-08): a 429 whose
// Retry-After is over 2 minutes means the daily cap, shown in Vietnamese with the wait in hours.
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import App from "./App";
import { t } from "./strings";

function mock429(retryAfter: string) {
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string) =>
      String(url).endsWith("/api/health")
        ? Response.json({ status: "ok" })
        : new Response("cap", { status: 429, headers: { "Retry-After": retryAfter } }),
    ),
  );
}
async function ask() {
  const user = userEvent.setup();
  await user.type(screen.getByRole("textbox", { name: t.questionLabel }), "x");
  await user.click(screen.getByRole("button", { name: t.send }));
}

beforeEach(() => localStorage.clear());
afterEach(() => vi.unstubAllGlobals());

it("long Retry-After shows the out-of-asks-today message with hours", async () => {
  mock429("10800");
  render(<App />);
  await ask();
  expect(await screen.findByText(/hôm nay/)).toHaveTextContent(/3 giờ/);
  expect(screen.queryByText(t.rateLimited(10800))).not.toBeInTheDocument();
  expect(screen.queryByText(/hỏi quá nhanh/)).not.toBeInTheDocument();
});

it("Retry-After of exactly 2 minutes keeps the rate-limit message", async () => {
  mock429("120");
  render(<App />);
  await ask();
  expect(await screen.findByText(t.rateLimited(120))).toBeInTheDocument();
  expect(screen.queryByText(/hôm nay/)).not.toBeInTheDocument();
});
