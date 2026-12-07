import type { components } from "../api/schema";

export type Citation = components["schemas"]["Citation"];
export type AskResponse = components["schemas"]["AskResponse"];
export type Segment = { type: "text"; text: string } | { type: "cite"; n: number };

const docOf = (pid: string) => pid.split("#")[0];
const escape = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

/** The API cites in words ("điểm c khoản 4 Điều 7 Nghị định 168/2024/NĐ-CP"),
 * not [n]: chips go right after the first mention of each cited document. */
export function linkCitations(answer: string, citations: Citation[]): Segment[] {
  const byDoc = new Map<string, number[]>();
  citations.forEach((c, i) => {
    const doc = docOf(c.provision_id);
    byDoc.set(doc, [...(byDoc.get(doc) ?? []), i + 1]);
  });
  const inserts: { at: number; ns: number[] }[] = [];
  for (const [doc, ns] of byDoc) {
    // not inside a longer number: "46/2016/…" must not match "146/2016/…"
    const m = new RegExp(`(?<![\\d/])${escape(doc)}`).exec(answer);
    if (m) inserts.push({ at: m.index + doc.length, ns });
  }
  inserts.sort((a, b) => a.at - b.at);
  const out: Segment[] = [];
  let pos = 0;
  for (const { at, ns } of inserts) {
    if (at > pos) out.push({ type: "text", text: answer.slice(pos, at) });
    pos = at;
    for (const n of ns) out.push({ type: "cite", n });
  }
  if (pos < answer.length) out.push({ type: "text", text: answer.slice(pos) });
  const placed = new Set(inserts.flatMap((x) => x.ns));
  citations.forEach((_, i) => {
    if (!placed.has(i + 1)) out.push({ type: "cite", n: i + 1 });
  });
  return out;
}
