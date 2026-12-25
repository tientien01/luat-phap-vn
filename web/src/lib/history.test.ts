// Source: plan m9a "Step 7 redesign" answer 3, SPEC §10 "Recent".
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import fine from "../fixtures/ask-fine.json";
import type { AskResponse } from "./citations";
import { type Conversation, HISTORY_KEY, loadHistory, nameOf, saveHistory, upsert } from "./history";

const conv = (id: string, name = id): Conversation => ({
  id,
  name,
  turns: [{ question: "q", askedAt: "2026-12-25T10:00:00.000Z", response: fine as unknown as AskResponse }],
});

beforeEach(() => localStorage.clear());
afterEach(() => vi.restoreAllMocks());

describe("history storage", () => {
  it("gives back what it saved, answers included", () => {
    saveHistory([conv("a"), conv("b")]);
    expect(loadHistory()).toEqual([conv("a"), conv("b")]);
  });

  it("keeps the 30 newest", () => {
    let list: Conversation[] = [];
    for (let i = 0; i < 31; i++) list = upsert(list, conv(`c${i}`));
    saveHistory(list);
    const ids = loadHistory().map((c) => c.id);
    expect(ids).toHaveLength(30);
    expect(ids[0]).toBe("c30");
    expect(ids).not.toContain("c0");
  });

  it("drops the oldest when the storage is full", () => {
    const real = Storage.prototype.setItem;
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(function (this: Storage, k, v) {
      if ((JSON.parse(v) as unknown[]).length > 2) throw new DOMException("full", "QuotaExceededError");
      real.call(this, k, v);
    });
    saveHistory([conv("new"), conv("mid"), conv("old")]);
    expect(loadHistory().map((c) => c.id)).toEqual(["new", "mid"]);
  });

  it.each(["not json", "{}", '[{"id":1}]', '[{"id":"x","name":"x","turns":[{"question":"q"}]}]'])(
    "ignores a damaged value: %s",
    (raw) => {
      localStorage.setItem(HISTORY_KEY, raw);
      expect(loadHistory()).toEqual([]);
    },
  );

  it("removes the old question-only list", () => {
    localStorage.setItem("luatgt.recent", '["x"]');
    loadHistory();
    expect(localStorage.getItem("luatgt.recent")).toBeNull();
  });

  it("a new turn moves its conversation to the top and keeps a chosen name", () => {
    const list = upsert([conv("a"), conv("b", "Tên tôi đặt")], conv("b", "tự động"));
    expect(list.map((c) => c.name)).toEqual(["Tên tôi đặt", "a"]);
  });
});

describe("conversation names", () => {
  it.each([
    ["Xe máy vượt đèn đỏ bị phạt bao nhiêu?", "Xe máy vượt đèn đỏ"],
    ["ô tô vượt đèn đỏ tháng 3/2021 thì bị phạt bao nhiêu tiền?", "Ô tô vượt đèn đỏ tháng 3/2021"],
    ["Xe máy vượt đèn đỏ, không đội mũ thì phạt tổng bao nhiêu?", "Xe máy vượt đèn đỏ, không đội mũ"],
    ["Mức phạt bao nhiêu?", "Mức phạt bao nhiêu"],
    ["Bằng lái có bao nhiêu điểm?", "Bằng lái có bao nhiêu điểm"],
  ])("%s → %s", (question, name) => expect(nameOf(question)).toBe(name));

  it("cuts a long question at a word", () => {
    const name = nameOf("xe tải chở hàng ".repeat(10));
    expect(name.length).toBeLessThanOrEqual(60);
    expect(name).toMatch(/(?:xe|tải|chở|hàng)…$/);
  });
});
