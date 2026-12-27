import { createContext, type ReactNode, useContext } from "react";
import Markdown from "react-markdown";
import { type Row, type Total, vehiclesDiffer, viewOf } from "../lib/answer";
import { type AskResponse, linkCitations } from "../lib/citations";
import { fineRange, formatDate, monthRange } from "../lib/format";
import { t } from "../strings";

const docLabel = (id: string) =>
  id.includes("/QH") ? `Luật ${id}` : id.includes("/NĐ-CP") ? `Nghị định ${id}` : id;

// DESIGN.md: bold only the amounts
const boldAmounts = (s: string) =>
  s.replace(/(?:\d{1,3}(?:\.\d{3})+(?: đồng)? (?:đến|–|-) )?\d{1,3}(?:\.\d{3})+ đồng/g, "**$&**");

type Cites = { count: number; active?: number; onOpen: (n: number) => void };
// a stable `a` component: an inline one remounts every chip on each render,
// which loses focus and the element tests hold
const CiteCtx = createContext<Cites>({ count: 0, onOpen: () => {} });

function Chip({ n }: { n: number }) {
  const { active, onOpen } = useContext(CiteCtx);
  return (
    <button
      type="button"
      aria-label={t.citation(n)}
      aria-pressed={active === n}
      onClick={() => onOpen(n)}
      className={`ease ml-0.5 min-h-6 min-w-6 rounded px-1.5 py-0.5 align-[1px] text-[0.8125rem] leading-none font-medium ${
        active === n ? "bg-primary text-white" : "bg-chip text-primary hover:bg-primary/15"
      }`}
    >
      {n}
    </button>
  );
}

function Link({ href, children }: { href?: string; children?: ReactNode }) {
  const { count } = useContext(CiteCtx);
  // only our own markers (1..count) become chips; a link the model wrote stays text
  const n = /^#cite-(\d+)$/.exec(href ?? "") ? Number(href!.slice(6)) : 0;
  return n < 1 || n > count ? <>{children}</> : <Chip n={n} />;
}

const MD_COMPONENTS = { a: Link };

function Prose({ text, r, trailing }: { text: string; r: AskResponse; trailing: boolean }) {
  const md = linkCitations(text, r.citations, trailing)
    .map((s) => (s.type === "text" ? boldAmounts(s.text) : ` [${s.n}](#cite-${s.n})`))
    .join("");
  return (
    <div className="[&_li]:my-1 [&_li]:pl-1 [&_p]:my-0 [&_p+p]:mt-3 [&_strong]:font-semibold [&_ul]:my-3 [&_ul]:list-disc [&_ul]:pl-5">
      {/* no images: a model-written ![](url) would call a third party */}
      <Markdown components={MD_COMPONENTS} disallowedElements={["img"]}>
        {md}
      </Markdown>
    </div>
  );
}

function AnswerTable({ rows, total, noTotal }: { rows: Row[]; total: Total | null; noTotal: boolean }) {
  const records = rows.map((x) => x.record);
  const named = rows.some((x) => x.name);
  const vehicle = !named || vehiclesDiffer(records);
  const suspended = records.some((x) => x.suspension_min_months !== null);
  const cell = "border-b border-line px-2.5 py-2 align-top first:pl-0 last:pr-0";
  const num = `${cell} text-right whitespace-nowrap tabular-nums`;
  const vehicleOf = (x: Row) => t.vehicle[x.record.vehicle_type ?? "other"];
  const chip = (x: Row) => x.n > 0 && <Chip n={x.n} />;
  const others = [...new Set(rows.filter((x) => x.n > 0 && x.record.other_penalties?.length).map((x) => x.n))];
  return (
    <>
      {/* focusable: a keyboard user must be able to scroll it on a phone */}
      <div tabIndex={0} role="region" aria-label={t.answerTable} className="mt-4 overflow-x-auto">
        <table className="w-full border-collapse text-table">
          <thead>
            <tr className="text-muted">
              <th scope="col" className={`${cell} text-left font-medium`}>{named ? t.behavior : t.vehicleCol}</th>
              {named && vehicle && <th scope="col" className={`${cell} text-left font-medium`}>{t.vehicleCol}</th>}
              <th scope="col" className={`${num} font-medium`}>{t.fine}</th>
              <th scope="col" className={`${num} font-medium`}>{t.points}</th>
              {suspended && <th scope="col" className={`${num} font-medium`}>{t.suspension}</th>}
            </tr>
          </thead>
          <tbody>
            {rows.map((x, i) => (
              <tr key={i}>
                <th scope="row" className={`${cell} min-w-40 text-left font-normal`}>
                  {named ? x.name : vehicleOf(x)} {chip(x)}
                </th>
                {named && vehicle && <td className={cell}>{vehicleOf(x)}</td>}
                <td className={num}>{fineRange(x.record.fine_min, x.record.fine_max)}</td>
                <td className={num}>{x.record.points_deducted || t.none}</td>
                {suspended && (
                  <td className={num}>{monthRange(x.record.suspension_min_months, x.record.suspension_max_months)}</td>
                )}
              </tr>
            ))}
          </tbody>
          {(total || noTotal) && (
            <tfoot className="font-semibold">
              <tr>
                <th scope="row" colSpan={named && vehicle ? 2 : 1} className="px-2.5 py-2 pl-0 text-left">
                  {t.total}
                </th>
                {total ? (
                  <>
                    <td className="px-2.5 py-2 text-right whitespace-nowrap tabular-nums">
                      {fineRange(total.fine_min, total.fine_max)}
                    </td>
                    <td className="px-2.5 py-2 text-right tabular-nums last:pr-0">{total.points || t.none}</td>
                    {suspended && <td />}
                  </>
                ) : (
                  <td colSpan={suspended ? 3 : 2} className="py-2 text-right">{t.noTotal}</td>
                )}
              </tr>
            </tfoot>
          )}
        </table>
      </div>
      {others.length > 0 && (
        <p className="mt-2 text-table text-muted">
          {t.otherPenalties} {others.map((n) => <Chip key={n} n={n} />)}
        </p>
      )}
    </>
  );
}

function PeriodList({ rows }: { rows: Row[] }) {
  const byVehicle = vehiclesDiffer(rows.map((x) => x.record));
  // several violations compared at once: name each. Without a short name the
  // decrees word one violation differently, so the text is no sign of two
  const byName = new Set(rows.map((x) => x.name)).size > 1 && rows.every((x) => x.named);
  return (
    <ul aria-label={t.periods} className="mt-4 list-disc space-y-2 pl-5">
      {rows.map(({ record: r, name, n }, i) => {
        const fine = fineRange(r.fine_min, r.fine_max);
        const prev = rows[i - 1];
        const same = prev?.record.vehicle_type === r.vehicle_type && (!byName || prev.name === name);
        const before = same ? prev.record : undefined;
        const who = [byName ? name : "", byVehicle ? t.vehicle[r.vehicle_type ?? "other"] : ""].filter(Boolean);
        const extra = [
          r.points_deducted ? t.minusPoints(r.points_deducted) : "",
          r.suspension_min_months !== null
            ? t.suspended(monthRange(r.suspension_min_months, r.suspension_max_months))
            : "",
          before && fine === fineRange(before.fine_min, before.fine_max) ? t.unchanged : "",
        ].filter(Boolean);
        return (
          <li key={i} className="pl-1">
            {who.length > 0 && `${who.join(", ")}: `}
            <span className="text-muted">
              {docLabel(r.document_id)}, {t.period(formatDate(r.valid_from), r.valid_to && formatDate(r.valid_to))}:
            </span>{" "}
            <strong className="font-semibold whitespace-nowrap tabular-nums">{fine}</strong>
            {extra.length > 0 && `, ${extra.join(", ")}`} {n > 0 && <Chip n={n} />}
          </li>
        );
      })}
    </ul>
  );
}

export function Answer({ r, active, onOpen }: { r: AskResponse; active?: number; onOpen: (n: number) => void }) {
  const view = viewOf(r);
  return (
    <CiteCtx.Provider value={{ count: r.citations.length, active, onOpen }}>
      <Prose text={view.prose} r={r} trailing={view.layout === "prose"} />
      {view.layout === "table" && <AnswerTable rows={view.rows} total={view.total} noTotal={view.noTotal} />}
      {view.layout === "periods" && <PeriodList rows={view.rows} />}
    </CiteCtx.Provider>
  );
}
