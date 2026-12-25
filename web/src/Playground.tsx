// Dev-only (/playground): every answer state side by side, from real API
// answers (src/fixtures, Azure 2026-12-07) plus edits of them.
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useState } from "react";
import { SourcesPanel } from "./components/SourcesPanel";
import { Turn, type TurnState } from "./components/Turn";
import fine from "./fixtures/ask-fine.json";
import past from "./fixtures/ask-past.json";
import refusal from "./fixtures/ask-refusal.json";
import tl from "./fixtures/ask-timeline.json";
import { fromResponse } from "./lib/agent";
import { type AgentResponse, otherPenalties } from "./lib/answer";
import type { AskResponse } from "./lib/citations";

const done = (id: number, question: string, response: unknown): TurnState => ({
  id,
  question,
  status: "done",
  draft: "",
  steps: fromResponse((response as Partial<AgentResponse>).steps),
  seconds: 12,
  response: response as AskResponse,
});

const states: [string, TurnState][] = [
  ["loading", { id: 1, question: "Xe máy vượt đèn đỏ bị phạt bao nhiêu?", status: "loading", draft: "", steps: [] }],
  ["streaming", { id: 2, question: "Xe máy vượt đèn đỏ bị phạt bao nhiêu?", status: "streaming", draft: fine.answer.slice(0, 60), steps: [] }],
  ["success", done(3, "Xe máy vượt đèn đỏ bị phạt bao nhiêu?", fine)],
  ["past date", done(4, "Ô tô vượt đèn đỏ tháng 3/2021 bị phạt bao nhiêu?", past)],
  ["compare over time", done(5, "Mức phạt vượt đèn đỏ xe máy thay đổi thế nào từ 2016?", tl)],
  ["low confidence", done(6, "Xe máy vượt đèn đỏ bị phạt bao nhiêu?", { ...fine, confidence: "low" })],
  ["refusal", done(7, "Thủ tục ly hôn thế nào?", refusal)],
  [
    "out-of-range date",
    done(8, "Xe máy vượt đèn đỏ năm 1990?", {
      ...refusal,
      intent: "fine_lookup",
      as_of_used: "1990-01-01",
      answer: "Ngày được hỏi nằm ngoài phạm vi dữ liệu của hệ thống.",
    }),
  ],
  ["error", { id: 9, question: "Xe máy vượt đèn đỏ bị phạt bao nhiêu?", status: "error", draft: "", steps: [] }],
  ["rate limited", { id: 10, question: "Xe máy vượt đèn đỏ bị phạt bao nhiêu?", status: "error", draft: "", steps: [], retryAfter: 42 }],
];

export default function Playground() {
  const [open, setOpen] = useState<{ turnId: number; n: number } | null>({ turnId: 4, n: 1 });
  const turn = states.find(([, s]) => s.id === open?.turnId)?.[1];
  return (
    <QueryClientProvider client={new QueryClient()}>
      <div className="grid lg:grid-cols-[minmax(0,1fr)_auto]">
        <main className="mx-auto w-full max-w-[816px] px-6 py-8">
          <h1 className="mb-8 text-xl font-semibold">Playground</h1>
          {states.map(([name, s]) => (
            <section key={name} className="mb-6 border-t border-dashed border-line pt-4">
              <h2 className="mb-3 font-mono text-xs text-muted">{name}</h2>
              <Turn
                turn={s}
                active={open?.turnId === s.id ? open.n : undefined}
                onOpen={(turnId, n) => setOpen({ turnId, n })}
                onRetry={() => {}}
              />
            </section>
          ))}
        </main>
        {open && turn?.response && (
          <div className="lg:sticky lg:top-0 lg:h-screen">
            <SourcesPanel
              citations={turn.response.citations}
              others={otherPenalties(turn.response, open.n)}
              n={open.n}
              onSelect={(n) => setOpen({ ...open, n })}
              onClose={() => setOpen(null)}
            />
          </div>
        )}
      </div>
    </QueryClientProvider>
  );
}
