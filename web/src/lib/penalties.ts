import type { Citation } from "./citations";
import { fineRange } from "./format";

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

/** One penalty card per vehicle type (DESIGN.md). */
export function citedRecords(
  structured: Record<string, unknown>[] | null | undefined,
  citations: Citation[],
): ViolationRecord[] {
  const seen = new Set<string>();
  return backedRecords(structured, citations).filter((r) => {
    const key = r.vehicle_type ?? "other";
    if (seen.has(key)) return false;
    seen.add(key);
    return true;
  });
}

export type TimelineRow = {
  document_id: string;
  valid_from: string;
  valid_to: string | null;
  fine: string;
  unchanged: boolean;
};

export function timeline(records: ViolationRecord[]): TimelineRow[] {
  const rows = [...records]
    .sort((a, b) => a.valid_from.localeCompare(b.valid_from))
    .map((r) => ({
      document_id: r.document_id,
      valid_from: r.valid_from,
      valid_to: r.valid_to,
      fine: fineRange(r.fine_min, r.fine_max),
      unchanged: false,
    }))
    // several records can back one period with the same fine: show it once
    .filter(
      (r, i, all) =>
        all.findIndex(
          (o) => o.document_id === r.document_id && o.valid_from === r.valid_from && o.fine === r.fine,
        ) === i,
    );
  rows.forEach((r, i) => (r.unchanged = i > 0 && r.fine === rows[i - 1].fine));
  return rows;
}
