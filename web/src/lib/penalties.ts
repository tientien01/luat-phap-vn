import type { Citation } from "./citations";

export type ViolationRecord = {
  provision_id: string;
  document_id: string;
  vehicle_type: string | null;
  fine_min: number | null;
  fine_max: number | null;
  suspension_min_months: number | null;
  suspension_max_months: number | null;
  points_deducted: number | null;
  source_ids?: string[];
  other_penalties?: string[]; // verbatim; absent in answers saved before 2026-12-26
  valid_from: string;
  valid_to: string | null;
};

const related = (a: string, b: string) =>
  a === b || a.startsWith(b + ".") || b.startsWith(a + ".");

/** Records a citation backs (US-01 AC4: a number shown is a cited record's). */
export function backedRecords(
  structured: Record<string, unknown>[] | null | undefined,
  citations: Citation[],
): ViolationRecord[] {
  return ((structured ?? []) as ViolationRecord[]).filter((r) =>
    citations.some(
      (c) =>
        related(r.provision_id, c.provision_id) ||
        (r.source_ids ?? []).includes(c.provision_id),
    ),
  );
}
