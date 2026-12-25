import type { Step } from "../lib/agent";
import { isAgent } from "../lib/answer";
import type { AskResponse } from "../lib/citations";
import { formatDate } from "../lib/format";
import { t } from "../strings";
import { Answer } from "./Answer";
import { Feedback } from "./Feedback";
import { RunningStep, StepsDone } from "./Steps";

export type TurnState = {
  id: number;
  question: string;
  status: "loading" | "streaming" | "done" | "error";
  draft: string;
  steps: Step[];
  oldDay?: string; // the day it was asked, for a reopened answer not from today
  seconds?: number;
  response?: AskResponse;
  retryAfter?: number;
};

export function Turn({
  turn,
  active,
  onOpen,
  onRetry,
}: {
  turn: TurnState;
  active?: number;
  onOpen: (turnId: number, n: number) => void;
  onRetry: (turn: TurnState) => void;
}) {
  const r = turn.response;
  return (
    // the latest of several turns fills the thread, so its question goes to the
    // top and a long answer starts in view
    <article className="mb-10 [&:last-child:not(:first-child)]:mb-0 [&:last-child:not(:first-child)]:min-h-[100cqh]">
      <p className="mb-6 ml-auto w-fit max-w-[80%] rounded-[18px] bg-bubble px-4 py-2.5 whitespace-pre-wrap">
        {turn.question}
      </p>
      {(turn.status === "loading" || (turn.status === "streaming" && turn.steps.length > 0)) && (
        <RunningStep steps={turn.steps} />
      )}
      {turn.status === "streaming" && turn.steps.length === 0 && (
        <p className="caret whitespace-pre-wrap">{turn.draft}</p>
      )}
      {turn.status === "error" && (
        <div role="alert" className="rounded-lg bg-danger-bg px-4 py-3 text-danger">
          {turn.retryAfter
            ? turn.retryAfter > 120 // a day limit: hours, not seconds
              ? t.outOfAsks(turn.retryAfter)
              : t.rateLimited(turn.retryAfter)
            : t.error}{" "}
          <button type="button" onClick={() => onRetry(turn)} className="ml-2 font-medium underline">
            {t.retry}
          </button>
        </div>
      )}
      {turn.status === "done" && r && (
        <section>
          <h2 className="sr-only">{t.answerHeading}</h2>
          {/* an old answer may be out of date: say when it was given */}
          {turn.oldDay && <p className="mb-2 text-sm text-muted">{t.askedOn(formatDate(turn.oldDay))}</p>}
          <StepsDone steps={turn.steps} seconds={turn.seconds} checked={isAgent(r) ? r.citations.length : 0} />
          {r.confidence === "low" && r.citations.length > 0 && (
            <p className="mb-3 rounded-lg bg-warn-bg px-4 py-2 text-table text-warn">{t.lowConfidence}</p>
          )}
          <Answer r={r} active={active} onOpen={(n) => onOpen(turn.id, n)} />
          {r.citations.length === 0 && <p className="mt-2 text-table text-muted">{t.scopeHint}</p>}
          <Feedback traceId={r.trace_id} />
        </section>
      )}
    </article>
  );
}
