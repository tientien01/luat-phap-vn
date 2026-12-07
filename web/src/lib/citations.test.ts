// Source: module contract `linkCitations`; US-02 AC2 (each citation reachable inline).
import { describe, expect, it } from "vitest";
import fine from "../fixtures/ask-fine.json";
import past from "../fixtures/ask-past.json";
import { linkCitations, type Segment } from "./citations";

type C = Parameters<typeof linkCitations>[1][number];
const cite = (id: string): C => ({
  provision_id: id,
  document_title: "x",
  path: "p",
  content: "c",
  valid_from: null,
  valid_to: null,
});
const text = (segs: Segment[]) =>
  segs.map((s) => (s.type === "text" ? s.text : "")).join("");
const cites = (segs: Segment[]) =>
  segs.flatMap((s) => (s.type === "cite" ? [s.n] : []));

describe("linkCitations", () => {
  it("puts the cite right after the first mention of the document (real fine answer)", () => {
    const segs = linkCitations(fine.answer, fine.citations);
    const mention = "168/2024/NĐ-CP";
    const idx = segs.findIndex((s) => s.type === "cite");
    expect(segs[idx]).toEqual({ type: "cite", n: 1 });
    const before = text(segs.slice(0, idx));
    expect(before.endsWith(mention)).toBe(true);
    expect(text(segs)).toBe(fine.answer);
  });

  it("inserts all cites of one document in citation order (real past answer)", () => {
    const segs = linkCitations(past.answer, past.citations);
    expect(cites(segs)).toEqual([1, 2]);
    const idx = segs.findIndex((s) => s.type === "cite");
    expect(segs[idx + 1]).toEqual({ type: "cite", n: 2 });
    expect(text(segs.slice(0, idx)).endsWith("100/2019/NĐ-CP")).toBe(true);
    expect(text(segs)).toBe(past.answer);
  });

  it("uses only the FIRST mention of a document", () => {
    const answer = "A 1/2020/NĐ-CP rồi lại 1/2020/NĐ-CP nữa.";
    const segs = linkCitations(answer, [cite("1/2020/NĐ-CP#D1")]);
    expect(cites(segs)).toEqual([1]);
    const idx = segs.findIndex((s) => s.type === "cite");
    expect(text(segs.slice(0, idx))).toBe("A 1/2020/NĐ-CP");
  });

  it("appends cites of documents never mentioned, each exactly once", () => {
    const answer = "Theo 1/2020/NĐ-CP thì phạt.";
    const segs = linkCitations(answer, [
      cite("1/2020/NĐ-CP#D1"),
      cite("9/2000/NĐ-CP#D2"),
    ]);
    expect(cites(segs).sort()).toEqual([1, 2]);
    expect(segs[segs.length - 1]).toEqual({ type: "cite", n: 2 });
    expect(text(segs)).toBe(answer);
  });

  it("no citations: a single unchanged text", () => {
    expect(text(linkCitations("abc", []))).toBe("abc");
    expect(cites(linkCitations("abc", []))).toEqual([]);
  });
});
