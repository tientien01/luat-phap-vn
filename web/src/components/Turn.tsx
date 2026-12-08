import { useMutation } from "@tanstack/react-query";
import { createContext, useContext, useState, type ReactNode } from "react";
import Markdown from "react-markdown";
import { sendFeedback } from "../lib/api";
import { linkCitations, type AskResponse } from "../lib/citations";
import { fineRange, formatDate, monthRange } from "../lib/format";
import { backedRecords, citedRecords, timeline, type ViolationRecord } from "../lib/penalties";
import { t } from "../strings";

export type TurnState = {
  id: number;
  question: string;
  status: "loading" | "streaming" | "done" | "error";
  draft: string;
  response?: AskResponse;
  retryAfter?: number;
};

type Open = (turnId: number, n: number) => void;

const docLabel = (id: string) =>
  id.includes("/QH") ? `Luật ${id}` : id.includes("/NĐ-CP") ? `Nghị định ${id}` : id;

// DESIGN.md: bold only the amounts
const boldAmounts = (s: string) => s.replace(/\d{1,3}(?:\.\d{3})+ đồng/g, "**$&**");

// a stable `a` component: an inline one remounts every chip on each render,
// which loses focus and the element tests hold
const ChipCtx = createContext<{ turnId: number; count: number; active?: number; onOpen: Open }>({
  turnId: 0,
  count: 0,
  onOpen: () => {},
});

function Chip({ href, children }: { href?: string; children?: ReactNode }) {
  const { turnId, count, active, onOpen } = useContext(ChipCtx);
  // only our own markers (1..count) become chips; a link the model wrote stays text
  const n = /^#cite-(\d+)$/.exec(href ?? "") ? Number(href!.slice(6)) : 0;
  if (n < 1 || n > count) return <>{children}</>;
  return (
    <button
      type="button"
      id={`cite-${turnId}-${n}`}
      aria-label={t.citation(n)}
      aria-pressed={active === n}
      onClick={() => onOpen(turnId, n)}
      className={`ease rounded px-1.5 py-0.5 align-[1px] text-[0.8125rem] leading-none font-medium ${
        active === n ? "bg-primary text-white" : "bg-chip text-primary hover:bg-primary/15"
      }`}
    >
      {n}
    </button>
  );
}

const MD_COMPONENTS = { a: Chip };

function AnswerText({ turn, active, onOpen }: { turn: TurnState; active?: number; onOpen: Open }) {
  const r = turn.response!;
  const md = linkCitations(r.answer, r.citations)
    .map((s) => (s.type === "text" ? boldAmounts(s.text) : ` [${s.n}](#cite-${s.n})`))
    .join("");
  return (
    <div className="[&_p]:my-0 [&_p+p]:mt-3 [&_strong]:font-semibold">
      <ChipCtx.Provider value={{ turnId: turn.id, count: r.citations.length, active, onOpen }}>
        {/* no images: a model-written ![](url) would call a third party */}
        <Markdown components={MD_COMPONENTS} disallowedElements={["img"]}>
          {md}
        </Markdown>
      </ChipCtx.Provider>
    </div>
  );
}

function PenaltyCard({ r }: { r: ViolationRecord }) {
  const rows: [string, string][] = [
    [t.fine, fineRange(r.fine_min, r.fine_max)],
    [t.points, r.points_deducted ? `${r.points_deducted} điểm` : t.none],
    [t.suspension, monthRange(r.suspension_min_months, r.suspension_max_months)],
  ];
  return (
    <section className="rounded-lg border border-line px-[18px] py-3.5">
      <h3 className="mb-2 text-sm font-medium text-muted">{t.vehicle[r.vehicle_type ?? "other"]}</h3>
      <dl className="grid grid-cols-[1fr_auto] gap-y-1.5">
        {rows.map(([k, v], i) => (
          <div key={k} className="contents">
            <dt className="text-muted">{k}</dt>
            <dd className={`text-right font-medium tabular-nums ${i === 0 && v !== t.none ? "font-semibold text-primary" : ""}`}>{v}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}

function Timeline({ records }: { records: ViolationRecord[] }) {
  return (
    <section aria-labelledby="tl" className="rounded-lg border border-line px-[18px] py-3.5">
      <h3 id="tl" className="mb-2 text-sm font-medium text-muted">{t.timeline}</h3>
      <ol className="space-y-2">
        {timeline(records).map((row) => (
          <li key={row.document_id + row.valid_from + row.fine} className="grid grid-cols-[1fr_auto] gap-x-4">
            <span>
              {docLabel(row.document_id)}
              <span className="block text-sm text-muted">
                {formatDate(row.valid_from)} – {row.valid_to ? formatDate(row.valid_to) : t.stillValid}
              </span>
            </span>
            <span className="text-right font-medium tabular-nums">
              {row.fine}
              {row.unchanged && <span className="block text-sm font-normal text-muted">{t.unchanged}</span>}
            </span>
          </li>
        ))}
      </ol>
    </section>
  );
}

function Feedback({ traceId }: { traceId: string }) {
  const [rating, setRating] = useState<1 | -1 | null>(null);
  const [comment, setComment] = useState("");
  const send = useMutation({ mutationFn: () => sendFeedback(traceId, rating!, comment.trim() || undefined) });
  if (send.isSuccess) return <p role="status" className="mt-3 text-sm text-ok">{t.thanks}</p>;
  const thumb = (v: 1 | -1, label: string, icon: string) => (
    <button
      type="button"
      aria-label={label}
      aria-pressed={rating === v}
      onClick={() => setRating(v)}
      className={`ease rounded-md border px-2 py-1 text-sm ${rating === v ? "border-primary bg-chip" : "border-transparent hover:border-line"}`}
    >
      {icon}
    </button>
  );
  return (
    <div className="mt-3">
      <div className="flex gap-1">
        {thumb(1, t.helpful, "👍")}
        {thumb(-1, t.notHelpful, "👎")}
      </div>
      {rating !== null && (
        <form
          className="mt-2 flex flex-col gap-2"
          onSubmit={(e) => {
            e.preventDefault();
            send.mutate();
          }}
        >
          <label className="text-sm text-muted">
            {t.commentLabel}
            <textarea
              value={comment}
              onChange={(e) => setComment(e.target.value)}
              maxLength={2000}
              rows={2}
              className="mt-1 block w-full rounded-md border border-input px-3 py-2 text-ink"
            />
          </label>
          <div className="flex items-center gap-3">
            <button type="submit" disabled={send.isPending} className="ease rounded-md bg-primary px-3 py-1.5 text-sm font-medium text-white hover:bg-primary-hover">
              {t.sendFeedback}
            </button>
            {send.isError && <span className="text-sm text-danger">{t.error}</span>}
          </div>
        </form>
      )}
    </div>
  );
}

export function Turn({
  turn,
  active,
  onOpen,
  onRetry,
}: {
  turn: TurnState;
  active?: number;
  onOpen: Open;
  onRetry: (turn: TurnState) => void;
}) {
  const r = turn.response;
  const compare = r?.intent === "compare_over_time";
  const backed = r ? backedRecords(r.structured, r.citations) : [];
  return (
    <article className="mb-10">
      <p className="mb-6 ml-auto w-fit max-w-[80%] rounded-lg bg-surface px-4 py-2.5">{turn.question}</p>
      {turn.status === "loading" && <p role="status" className="text-muted">{t.loading}</p>}
      {turn.status === "streaming" && <p className="caret whitespace-pre-wrap">{turn.draft}</p>}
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
      <div aria-live="polite" aria-busy={turn.status !== "done"}>
      {turn.status === "done" && r && (
        <>
          <p className="mb-2 text-[0.8125rem] text-muted">
            {r.as_of_until
              ? t.appliedPeriod(formatDate(r.as_of_used), formatDate(r.as_of_until))
              : t.appliedAsOf(formatDate(r.as_of_used))}
          </p>
          {r.confidence === "low" && r.citations.length > 0 && (
            <p className="mb-3 rounded-lg bg-warn-bg px-4 py-2 text-sm text-warn">{t.lowConfidence}</p>
          )}
          <AnswerText turn={turn} active={active} onOpen={onOpen} />
          {r.citations.length === 0 && <p className="mt-2 text-sm text-muted">{t.scopeHint}</p>}
          <div className="mt-5 space-y-3">
            {compare
              ? backed.length > 0 && <Timeline records={backed} />
              : citedRecords(r.structured, r.citations).map((rec) => <PenaltyCard key={rec.provision_id} r={rec} />)}
          </div>
          <Feedback traceId={r.trace_id} />
        </>
      )}
      </div>
    </article>
  );
}
