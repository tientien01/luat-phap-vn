// Agent steps (SPEC §17.6): SSE step_start / step_end → one changing line, then a list.
import type { components } from "../api/schema";
import { t } from "../strings";

export type Step = { index: number; tool: string; args?: unknown; status: string; ms?: number };
export type StepEvent =
  | { event: "step_start"; data: { index: number; tool: string; args: unknown } }
  | { event: "step_end"; data: { index: number; tool: string; status: string; ms: number } };

export const RUNNING = "running";

/** The steps after one more event. An end without its start still counts. */
export function reduceSteps(steps: Step[], e: StepEvent): Step[] {
  const { index } = e.data;
  const old = steps.find((s) => s.index === index);
  const next: Step =
    e.event === "step_start"
      ? { ...e.data, status: RUNNING }
      : { ...e.data, args: old?.args };
  return [...steps.filter((s) => s.index !== index), next].sort((a, b) => a.index - b.index);
}

export const fromResponse = (steps: components["schemas"]["AgentStep"][] | undefined): Step[] =>
  (steps ?? []).map((s, index) => ({ index, ...s }));

const list = (args: unknown, key: string): string[] => {
  const v = (args as Record<string, unknown> | null)?.[key];
  return Array.isArray(v) ? v.filter((x): x is string => typeof x === "string") : [];
};
const text = (args: unknown, key: string): string => {
  const v = (args as Record<string, unknown> | null)?.[key];
  return typeof v === "string" ? v : "";
};

/** "168/2024/NĐ-CP#D7.K7.c" → "điểm c khoản 7 Điều 7 Nghị định 168/2024/NĐ-CP" */
function provision(ref: string): string {
  const m = /^([^#]+)#D(\w+)(?:\.K(\w+))?(?:\.(\w+))?$/u.exec(ref);
  if (!m) return ref;
  const [, doc, article, clause, point] = m;
  const kind = doc.includes("/QH") ? "Luật" : doc.includes("/NĐ-CP") ? "Nghị định" : "văn bản";
  return `${point ? `điểm ${point} ` : ""}${clause ? `khoản ${clause} ` : ""}Điều ${article} ${kind} ${doc}`;
}

export function stepLabel({ tool, args }: Step): string {
  switch (tool) {
    case "resolve_date":
      return t.step.date;
    case "lookup_violation": {
      const behaviors = list(args, "behaviors");
      return behaviors.length > 1
        ? `${t.step.lookupMany(behaviors.length)}: ${behaviors.join("; ")}`
        : t.step.lookup(behaviors[0] ?? "");
    }
    case "search_provisions":
      return t.step.search;
    case "get_provision":
      return t.step.provision(provision(text(args, "ref")));
    case "compute_total_fine":
      return t.step.total;
    default:
      return t.step.other;
  }
}

/** What went wrong in a finished step, or "" (US-10: never hidden). */
export const stepProblem = (s: Step): string =>
  s.status === "not_found" ? t.step.notFound : ["ok", "repeat", RUNNING].includes(s.status) ? "" : t.step.failed;

/** Short text for the status region: events only, no provision wording. */
export function stepAnnouncement({ tool, args }: Step): string {
  if (tool !== "lookup_violation") return "";
  return t.step.lookupMany(Math.max(1, list(args, "behaviors").length));
}
