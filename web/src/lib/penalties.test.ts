// Source: module contract `penalties.ts`; US-01 AC4 (numbers shown equal a cited record); US-05 AC3.
import { describe, expect, it } from "vitest";
import fine from "../fixtures/ask-fine.json";
import past from "../fixtures/ask-past.json";
import timelineFx from "../fixtures/ask-timeline.json";
import { t } from "../strings";
import { citedRecords, timeline } from "./penalties";

type Cit = Parameters<typeof citedRecords>[1][number];
const cit = (id: string): Cit => ({
  provision_id: id,
  document_title: "x",
  path: "p",
  content: "c",
  valid_from: null,
  valid_to: null,
});
const rec = (o: Record<string, unknown>) => ({ vehicle_type: "car", ...o });

describe("citedRecords", () => {
  it("returns [] for null structured", () => {
    expect(citedRecords(null, [cit("X#D1")])).toEqual([]);
  });

  it("keeps only the record backed by the citation (real fine answer)", () => {
    const out = citedRecords(fine.structured, fine.citations);
    expect(out.map((r) => r.provision_id)).toEqual(["168/2024/NĐ-CP#D7.K4.c"]);
  });

  it("matches via source_ids", () => {
    const r = rec({ provision_id: "X#D1.K1.a", source_ids: ["X#D1.K1", "X#D1.K1.a"] });
    expect(citedRecords([r], [cit("X#D1.K1")])).toEqual([r]);
  });

  it("matches ids that differ by a '.'-suffix, both directions", () => {
    const a = rec({ provision_id: "X#D5.K5.a" });
    expect(citedRecords([a], [cit("X#D5.K5")])).toEqual([a]);
    const b = rec({ provision_id: "X#D5.K5" });
    expect(citedRecords([b], [cit("X#D5.K5.a")])).toEqual([b]);
  });

  it("does not match unrelated prefixes (D5 vs D50)", () => {
    expect(citedRecords([rec({ provision_id: "X#D50" })], [cit("X#D5")])).toEqual([]);
  });

  it("at most one record per vehicle_type, first in structured order; null counts as 'other'", () => {
    const s = [
      rec({ provision_id: "X#D1", vehicle_type: "car", n: 1 }),
      rec({ provision_id: "X#D1.a", vehicle_type: "car", n: 2 }),
      rec({ provision_id: "X#D1", vehicle_type: null, n: 3 }),
      rec({ provision_id: "X#D1", vehicle_type: undefined, n: 4 }),
    ];
    const out = citedRecords(s, [cit("X#D1")]);
    expect(out.map((r) => (r as Record<string, unknown>).n)).toEqual([1, 3]);
  });

  it("keeps structured order", () => {
    const s = [
      rec({ provision_id: "X#B", vehicle_type: "car" }),
      rec({ provision_id: "X#A", vehicle_type: "motorbike" }),
    ];
    const out = citedRecords(s, [cit("X#A"), cit("X#B")]);
    expect(out.map((r) => r.provision_id)).toEqual(["X#B", "X#A"]);
  });

  it("real past answer: only the cited car record", () => {
    const out = citedRecords(past.structured, past.citations);
    expect(out).toHaveLength(1);
    expect(out[0].provision_id).toBe("100/2019/NĐ-CP#D5.K5.a");
  });

  it("real timeline answer: uncited records dropped", () => {
    const out = citedRecords(timelineFx.structured, timelineFx.citations);
    expect(out.map((r) => r.provision_id)).toEqual(["46/2016/NĐ-CP#D46.K4"]);
  });
});

describe("timeline", () => {
  it("sorts by valid_from, formats fine, flags unchanged rows", () => {
    const rows = timeline(([
      { document_id: "B", valid_from: "2025-01-01", valid_to: null, fine_min: 800000, fine_max: 1000000 },
      { document_id: "A", valid_from: "2020-01-01", valid_to: "2025-01-01", fine_min: 800000, fine_max: 1000000 },
      { document_id: "Z", valid_from: "2016-08-01", valid_to: "2020-01-01", fine_min: 300000, fine_max: 400000 },
    ]) as never);
    expect(rows).toEqual([
      { document_id: "Z", valid_from: "2016-08-01", valid_to: "2020-01-01", fine: "300.000 – 400.000 đ", unchanged: false },
      { document_id: "A", valid_from: "2020-01-01", valid_to: "2025-01-01", fine: "800.000 – 1.000.000 đ", unchanged: false },
      { document_id: "B", valid_from: "2025-01-01", valid_to: null, fine: "800.000 – 1.000.000 đ", unchanged: true },
    ]);
  });

  it("fine is t.none when both bounds are null", () => {
    const rows = timeline(([
      { document_id: "A", valid_from: "2020-01-01", valid_to: null, fine_min: null, fine_max: null },
    ]) as never);
    expect(rows[0].fine).toBe(t.none);
  });
});
