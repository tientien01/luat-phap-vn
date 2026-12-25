// Source: module contract `linkCitations`; US-02 AC2 (each citation reachable inline).
import { describe, expect, it } from "vitest";
import fine from "../fixtures/ask-fine.json";
import vehicles from "../fixtures/fast-vehicles.json";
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
  it("puts the cite in the place of the words that name it (real fine answer)", () => {
    const segs = linkCitations(fine.answer, fine.citations);
    expect(segs).toEqual([
      { type: "text", text: "Xe máy vượt đèn đỏ bị phạt tiền từ 800.000 đồng đến 1.000.000 đồng" },
      { type: "cite", n: 1 },
      { type: "text", text: "." },
    ]);
  });

  it("replaces a citation in brackets, and every repeat of it", () => {
    const path = "điểm a khoản 2 Điều 6 Nghị định 1/2020/NĐ-CP";
    const segs = linkCitations(`A (${path}). B, theo ${path}.`, [{ ...cite("1/2020/NĐ-CP#D6.K2.a"), path }]);
    expect(text(segs)).toBe("A. B.");
    expect(cites(segs)).toEqual([1, 1]);
  });

  it("keeps the words when one is part of a list, or of the sentence", () => {
    const path = "khoản 14 Điều 2 Luật 36/2024/QH15";
    for (const answer of [`Xem ${path}.`, `Phạt tiền theo ${path} và khoản 1 Điều 70 Luật 36/2024/QH15.`]) {
      const segs = linkCitations(answer, [{ ...cite("36/2024/QH15#D2.K14"), path }]);
      expect(text(segs)).toBe(answer);
      expect(cites(segs)).toEqual([1]);
    }
  });

  it("puts the cites of a shortened list after that list, not after the first (real answer)", () => {
    const r = vehicles.events.at(-1)![1] as { answer: string; citations: C[] };
    const lines: number[][] = [[]];
    for (const x of linkCitations(r.answer, r.citations)) {
      if (x.type === "cite") lines.at(-1)!.push(x.n);
      else for (let i = 1; i < x.text.split("\n").length; i++) lines.push([]);
    }
    expect(lines.filter((l) => l.length > 0)).toEqual([[1, 2], [3, 4], [5], [6], [7]]);
  });

  it("leaves out unplaced cites when the rows show them", () => {
    expect(cites(linkCitations("abc", [cite("1/2020/NĐ-CP#D1")], false))).toEqual([]);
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
