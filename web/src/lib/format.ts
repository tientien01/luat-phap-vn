import { t } from "../strings";

export const formatDate = (iso: string) => iso.slice(0, 10).split("-").reverse().join("/");

/** The local calendar day ("2026-12-25") of a time. */
export function localDay(time: string | Date): string {
  const d = new Date(time);
  const two = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${two(d.getMonth() + 1)}-${two(d.getDate())}`;
}

export const formatVnd = (n: number) => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ".");

export function fineRange(min?: number | null, max?: number | null): string {
  if (min == null && max == null) return t.none;
  if (min == null || max == null || min === max) return `${formatVnd((min ?? max)!)} đ`;
  return `${formatVnd(min)} – ${formatVnd(max)} đ`;
}

export function monthRange(min?: number | null, max?: number | null): string {
  if (min == null && max == null) return t.none;
  if (min == null || max == null || min === max) return `${min ?? max} tháng`;
  return `${min} – ${max} tháng`;
}
