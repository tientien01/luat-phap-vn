// Source: module contract `format.ts`; DESIGN.md (dd/MM/yyyy, "800.000 – 1.000.000 đ").
import { describe, expect, it } from "vitest";
import { t } from "../strings";
import { fineRange, formatDate, formatVnd } from "./format";

describe("format", () => {
  it("formatDate renders dd/MM/yyyy", () => {
    expect(formatDate("2026-12-07")).toBe("07/12/2026");
  });
  it("formatVnd uses dot thousands separators", () => {
    expect(formatVnd(800000)).toBe("800.000");
    expect(formatVnd(1000000)).toBe("1.000.000");
  });
  it("fineRange: range with en dash", () => {
    expect(fineRange(800000, 1000000)).toBe("800.000 – 1.000.000 đ");
  });
  it("fineRange: single value when min === max", () => {
    expect(fineRange(800000, 800000)).toBe("800.000 đ");
  });
  it("fineRange: none when both null", () => {
    expect(fineRange(null, null)).toBe(t.none);
  });
});
