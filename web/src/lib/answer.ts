// What an answer shows (SPEC §10): prose, then a table or a period list.
// Every value comes from the API's records, never from the model's text.
import type { AskResponse, Citation } from "./citations";
import type { components } from "../api/schema";
import { backedRecords, type ViolationRecord } from "./penalties";

export type AgentResponse = components["schemas"]["AgentResponse"];
/** `row_view` in src/luatgt/agent/guard.py (the schema leaves rows untyped) */
type AgentRow = Omit<ViolationRecord, "points_deducted" | "document_id"> & {
  name: string | null;
  behavior_text: string;
  points: number | null;
};
export type Total = { fine_min: number; fine_max: number; points: number | null };
/** `named`: the short name of the answer, not the legal text */
export type Row = { record: ViolationRecord; name: string | null; named?: boolean; n: number };
export type View = {
  prose: string;
  layout: "prose" | "table" | "periods";
  rows: Row[];
  total: Total | null;
  noTotal: boolean; // one offender's violations, but no total can be given
};

export const isAgent = (r: AskResponse): r is AgentResponse =>
  (r as Partial<AgentResponse>).route === "agent";

const related = (a: string, b: string) => a === b || a.startsWith(b + ".") || b.startsWith(a + ".");

/** The [n] of a record's source, 0 when no citation covers it. A provision
 * amended in place has one source per period: the record's own comes first. */
export function citationNumber(r: ViolationRecord, citations: Citation[]): number {
  const same = (c: Citation) => c.provision_id === r.provision_id;
  const own = citations.findIndex((c) => same(c) && c.valid_from === r.valid_from);
  const exact = own >= 0 ? own : citations.findIndex(same);
  return 1 + (exact >= 0 ? exact : citations.findIndex((c) => related(c.provision_id, r.provision_id)));
}

/** No day on which every record is valid: they are periods to compare. */
export function arePeriods(records: ViolationRecord[]): boolean {
  const start = records.map((r) => r.valid_from).sort().at(-1) ?? "";
  return records.some((r) => r.valid_to !== null && r.valid_to <= start);
}

export const vehiclesDiffer = (records: ViolationRecord[]) =>
  new Set(records.map((r) => r.vehicle_type ?? "other")).size > 1;

const BULLET = /^\s*[-*•]\s+/;
const amounts = (s: string) => (s.match(/\d{1,3}(?:\.\d{3})+/g) ?? []).map((x) => Number(x.replaceAll(".", "")));

// words a bullet may use for its vehicle, fine, points and suspension
const PLAIN = new Set(
  ("ô tô mô tô xe gắn máy kéo chuyên dùng đạp thô sơ người đi bộ điều khiển lái loại tương tự các và với đối " +
    "mức phạt tiền là bị từ đến đồng trừ điểm trên giấy phép bằng tước quyền sử dụng tháng theo").split(" "),
);

/** The bullet holds nothing but the row's own values: a behavior, a condition
 * or another number would be lost in the table. */
function onlySays(bullet: string, x: ViolationRecord, citations: Citation[]): boolean {
  let s = bullet.replace(BULLET, "");
  for (const c of citations) s = s.replaceAll(c.path, " ");
  const values = [x.fine_min, x.fine_max, x.points_deducted, x.suspension_min_months, x.suspension_max_months];
  return (s.toLowerCase().match(/[\p{L}]+|\d+(?:\.\d+)*/gu) ?? []).every((w) =>
    /^\d/.test(w) ? values.includes(Number(w.replaceAll(".", ""))) : PLAIN.has(w),
  );
}

/** A fast answer lists one bullet per fine. When the records differ in vehicle
 * type and say exactly what the bullets say, a table takes their place;
 * otherwise the bullets stay, so nothing the answer states is lost. */
function fastTable(r: AskResponse): { prose: string; rows: Row[] } | null {
  const lines = r.answer.split("\n");
  const bullets = lines.filter((l) => BULLET.test(l));
  const rest = lines.filter((l) => !BULLET.test(l));
  const records = backedRecords(r.structured, r.citations);
  if (bullets.length < 2 || arePeriods(records) || !vehiclesDiffer(records)) return null;
  if (rest.some((l) => /^\s+\S/.test(l))) return null; // a bullet's second line
  const taken = new Set<ViolationRecord>();
  for (const b of bullets) {
    const said = amounts(b);
    const match = records.find(
      (x) =>
        !taken.has(x) &&
        said.length === 2 &&
        x.fine_min === said[0] &&
        x.fine_max === said[1] &&
        r.citations.some((c) => b.includes(c.path) && c.provision_id === x.provision_id),
    );
    if (!match || !onlySays(b, match, r.citations)) return null;
    taken.add(match);
  }
  return {
    prose: rest.join("\n").trim(),
    rows: [...taken].map((record) => ({ record, name: null, n: citationNumber(record, r.citations) })),
  };
}

const agentRows = (r: AgentResponse) =>
  ((r.rows ?? []) as unknown as AgentRow[]).map(({ points, ...x }) => ({
    ...x,
    points_deducted: points,
    document_id: x.provision_id.split("#")[0],
  }));

/** The other sanctions (confiscation, a forced repair…) of the rows whose
 * source is [n]: they stand in other clauses than the cited one, so the
 * source panel shows them beside it (US-10 AC1). */
export function otherPenalties(r: AskResponse, n: number): string[] {
  const records: ViolationRecord[] = isAgent(r) ? agentRows(r) : viewOf(r).rows.map((x) => x.record);
  return [
    ...new Set(records.filter((x) => citationNumber(x, r.citations) === n).flatMap((x) => x.other_penalties ?? [])),
  ];
}

export function viewOf(r: AskResponse): View {
  const plain: View = { prose: r.answer, layout: "prose", rows: [], total: null, noTotal: false };
  if (!isAgent(r)) {
    const table = fastTable(r);
    return table ? { ...plain, ...table, layout: "table" } : plain;
  }
  const rows = agentRows(r);
  if (rows.length < 2) return { ...plain, prose: r.summary };
  const periods = arePeriods(rows);
  // one timeline per vehicle type, each oldest first (US-03 AC1)
  const vehicles = [...new Set(rows.map((x) => x.vehicle_type))];
  const ordered = periods
    ? vehicles.flatMap((v) =>
        rows.filter((x) => x.vehicle_type === v).sort((a, b) => a.valid_from.localeCompare(b.valid_from)),
      )
    : rows;
  const total = periods ? null : ((r.total ?? null) as Total | null);
  return {
    prose: r.summary,
    layout: periods ? "periods" : "table",
    rows: ordered.map((record) => ({
      record,
      name: record.name ?? record.behavior_text,
      named: record.name !== null,
      n: citationNumber(record, r.citations),
    })),
    total,
    // rows of different vehicles are alternatives: nothing to add up
    noTotal: !periods && total === null && !vehiclesDiffer(rows),
  };
}
