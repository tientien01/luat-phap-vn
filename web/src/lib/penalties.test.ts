// Source: module contract `penalties.ts`; US-01 AC4 (numbers shown equal a cited record); US-05 AC3.
import { describe, expect, it } from "vitest";
import fine from "../fixtures/ask-fine.json";
import { backedRecords } from "./penalties";

type Cit = Parameters<typeof backedRecords>[1][number];
const cit = (id: string): Cit => ({
  provision_id: id,
  document_title: "x",
  path: "p",
  content: "c",
  valid_from: null,
  valid_to: null,
});
const rec = (o: Record<string, unknown>) => ({ vehicle_type: "car", ...o });

describe("backedRecords", () => {
  it("returns [] for null structured", () => {
    expect(backedRecords(null, [cit("X#D1")])).toEqual([]);
  });

  it("keeps only the record backed by the citation (real fine answer)", () => {
    const out = backedRecords(fine.structured, fine.citations);
    expect(out.map((r) => r.provision_id)).toEqual(["168/2024/NĐ-CP#D7.K4.c"]);
  });

  it("matches via source_ids", () => {
    const r = rec({ provision_id: "X#D1.K1.a", source_ids: ["X#D1.K1", "X#D1.K1.a"] });
    expect(backedRecords([r], [cit("X#D1.K1")])).toEqual([r]);
  });

  it("matches ids that differ by a '.'-suffix, both directions", () => {
    const a = rec({ provision_id: "X#D5.K5.a" });
    expect(backedRecords([a], [cit("X#D5.K5")])).toEqual([a]);
    const b = rec({ provision_id: "X#D5.K5" });
    expect(backedRecords([b], [cit("X#D5.K5.a")])).toEqual([b]);
  });

  it("does not match unrelated prefixes (D5 vs D50)", () => {
    expect(backedRecords([rec({ provision_id: "X#D50" })], [cit("X#D5")])).toEqual([]);
  });

  it("keeps structured order", () => {
    const s = [
      rec({ provision_id: "X#B", vehicle_type: "car" }),
      rec({ provision_id: "X#A", vehicle_type: "motorbike" }),
    ];
    const out = backedRecords(s, [cit("X#A"), cit("X#B")]);
    expect(out.map((r) => r.provision_id)).toEqual(["X#B", "X#A"]);
  });
});
