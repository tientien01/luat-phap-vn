// "Gần đây" (SPEC §10): whole conversations, in this browser only.
import type { AskResponse } from "./citations";

export type SavedTurn = { question: string; askedAt: string; seconds?: number; response: AskResponse };
export type Conversation = { id: string; name: string; turns: SavedTurn[] };

export const HISTORY_KEY = "ranhluat.history.v1";
const OLD_KEY = "luatgt.recent"; // questions only, before the 2026-12 redesign
export const MAX_CONVERSATIONS = 30;
export const MAX_NAME = 60;

const isConversation = (c: unknown): c is Conversation => {
  const x = c as Conversation | null;
  return (
    typeof x?.id === "string" &&
    typeof x.name === "string" &&
    Array.isArray(x.turns) &&
    x.turns.length > 0 &&
    x.turns.every(
      (u) =>
        typeof u?.question === "string" &&
        typeof u.askedAt === "string" &&
        typeof u.response?.answer === "string" &&
        Array.isArray(u.response.citations),
    )
  );
};

export function loadHistory(): Conversation[] {
  try {
    localStorage.removeItem(OLD_KEY);
    const v: unknown = JSON.parse(localStorage.getItem(HISTORY_KEY) ?? "[]");
    return Array.isArray(v) ? v.filter(isConversation).slice(0, MAX_CONVERSATIONS) : [];
  } catch {
    return [];
  }
}

/** Writes the newest conversations that fit: a full storage drops the oldest,
 * a blocked one keeps nothing. Never throws, so an ask cannot break on it. */
export function saveHistory(list: Conversation[]): void {
  for (let n = Math.min(list.length, MAX_CONVERSATIONS); n >= 0; n--) {
    try {
      localStorage.setItem(HISTORY_KEY, JSON.stringify(list.slice(0, n)));
      return;
    } catch {
      // try again without the oldest one
    }
  }
}

/** The list with `c` first, once. Its own name wins: the user may have renamed it. */
export function upsert(list: Conversation[], c: Conversation): Conversation[] {
  const old = list.find((x) => x.id === c.id);
  const rest = list.filter((x) => x.id !== c.id);
  return [{ ...c, name: old?.name ?? c.name }, ...rest].slice(0, MAX_CONVERSATIONS);
}

// "… bị phạt bao nhiêu?", "… thì mức phạt là bao nhiêu tiền?": every question
// ends like this, so it says nothing in a list
const TAIL =
  /[\s,]*(?:thì\s+)?(?:sẽ\s+)?(?:có\s+)?(?:(?:bị\s+)?(?:xử\s+)?phạt|mức\s+phạt)(?:\s+tiền)?(?:\s+tổng)?(?:\s+cộng)?(?:\s+là)?\s+(?:bao\s+nhiêu|thế\s+nào|như\s+thế\s+nào|ra\s+sao|không)(?:\s+tiền)?$/iu;

/** A conversation's name from its first question, by code (no model call). */
export function nameOf(question: string): string {
  const q = question.normalize("NFC").replace(/\s+/g, " ").trim().replace(/[?!.…\s]+$/u, "");
  let name = q.replace(TAIL, "").trim() || q || question.trim();
  if (name.length > MAX_NAME) {
    const cut = name.slice(0, MAX_NAME - 1);
    name = `${cut.slice(0, cut.lastIndexOf(" ") > 20 ? cut.lastIndexOf(" ") : cut.length)}…`;
  }
  return name.charAt(0).toUpperCase() + name.slice(1);
}
