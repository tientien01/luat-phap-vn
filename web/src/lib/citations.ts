import type { components } from "../api/schema";

export type Citation = components["schemas"]["Citation"];
export type AskResponse = components["schemas"]["AskResponse"];
export type Segment = { type: "text"; text: string } | { type: "cite"; n: number };

const docOf = (pid: string) => pid.split("#")[0];
const escape = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

const LIST = /(?:(?:điểm\s+\p{L}\s+)?khoản\s+\d+\p{L}?(?:\s*(?:,|;|và)\s*(?:và\s+)?|\s+))+Điều\s+\d+\p{L}?\s+(?:Nghị định|Luật)\s+([\d]+\/\d{4}\/[\p{L}\d-]+)/giu;

/** "điểm c khoản 7, điểm b khoản 13 Điều 7 Nghị định …": several provisions of
 * one Article under one document number. Their chips go after that number. */
function listed(answer: string, citations: Citation[], skip: Set<number>) {
  const out: { at: number; end: number; ns: number[] }[] = [];
  const seen = new Set(skip);
  for (const m of answer.matchAll(LIST)) {
    const tail = m[0].slice(m[0].search(/Điều\s/iu));
    const units = m[0].match(/(?:điểm\s+\p{L}\s+)?khoản\s+\d+\p{L}?/giu) ?? [];
    const ns = units
      .map((u) => citations.findIndex((c) => c.path.toLowerCase() === `${u} ${tail}`.replace(/\s+/g, " ").toLowerCase()) + 1)
      .filter((n) => n > 0 && !seen.has(n));
    ns.forEach((n) => seen.add(n));
    const at = m.index + m[0].length;
    if (ns.length > 0) out.push({ at, end: at, ns });
  }
  return out;
}

/** The API cites in words ("…, theo điểm c khoản 4 Điều 7 Nghị định
 * 168/2024/NĐ-CP"), not [n]. Words that are a source's whole path, after
 * "theo" or in brackets, become its chip; any other mention keeps its words,
 * with the chip after the first mention of the document. */
export function linkCitations(answer: string, citations: Citation[], trailing = true): Segment[] {
  const spans: { at: number; end: number; ns: number[] }[] = [];
  citations.forEach((c, i) => {
    const path = escape(c.path);
    const re = new RegExp(
      `[ \\t]*\\((?:theo\\s+)?${path}\\)|,?[ \\t]*(?<![\\p{L}])theo\\s+${path}(?!\\s+và\\s|,\\s*(?:điểm|khoản|Điều)\\s)`,
      "giu",
    );
    for (const m of answer.matchAll(re)) {
      const end = m.index + m[0].length;
      // one provision amended in place has a source per period: show them all
      const ns = citations.flatMap((o, k) => (o.path === c.path ? [k + 1] : []));
      if (!spans.some((x) => m.index < x.end && x.at < end)) spans.push({ at: m.index, end, ns: ns.length ? ns : [i + 1] });
    }
  });
  const replaced = new Set(spans.flatMap((x) => x.ns));
  for (const x of listed(answer, citations, replaced)) {
    spans.push(x);
    x.ns.forEach((n) => replaced.add(n));
  }
  const byDoc = new Map<string, number[]>();
  citations.forEach((c, i) => {
    if (replaced.has(i + 1)) return;
    const doc = docOf(c.provision_id);
    byDoc.set(doc, [...(byDoc.get(doc) ?? []), i + 1]);
  });
  for (const [doc, ns] of byDoc) {
    // not inside a longer number: "46/2016/…" must not match "146/2016/…"
    for (const m of answer.matchAll(new RegExp(`(?<![\\d/])${escape(doc)}`, "g"))) {
      const at = m.index + doc.length;
      if (spans.some((x) => x.at < at && at <= x.end)) continue; // those words are gone
      spans.push({ at, end: at, ns });
      break;
    }
  }
  spans.sort((a, b) => a.at - b.at);
  const out: Segment[] = [];
  let pos = 0;
  for (const { at, end, ns } of spans) {
    if (at > pos) out.push({ type: "text", text: answer.slice(pos, at) });
    pos = end;
    for (const n of ns) out.push({ type: "cite", n });
  }
  if (pos < answer.length) out.push({ type: "text", text: answer.slice(pos) });
  const placed = new Set(spans.flatMap((x) => x.ns));
  citations.forEach((_, i) => {
    // `trailing` off: the rows under the text show the rest
    if (trailing && !placed.has(i + 1)) out.push({ type: "cite", n: i + 1 });
  });
  return out;
}
