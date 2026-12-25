import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useCallback, useEffect, useRef, useState } from "react";
import { Composer } from "./components/Composer";
import { Sidebar } from "./components/Sidebar";
import { SourcesPanel } from "./components/SourcesPanel";
import { Turn, type TurnState } from "./components/Turn";
import { fromResponse, reduceSteps, stepAnnouncement } from "./lib/agent";
import { type AgentResponse, otherPenalties } from "./lib/answer";
import { ApiError, askStream, health } from "./lib/api";
import { localDay } from "./lib/format";
import { type Conversation, HISTORY_KEY, loadHistory, nameOf, saveHistory, upsert } from "./lib/history";
import { t } from "./strings";

const RAIL_KEY = "ranhluat.rail";
const WAKE_AFTER_MS = 3_000; // US-08
const GIVE_UP_MS = 60_000;

const newId = () => `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`;

function loadRail(): boolean {
  try {
    return localStorage.getItem(RAIL_KEY) === "1";
  } catch {
    return false;
  }
}

/** US-08: "waking up" after 3 s without /api/health, retry after 60 s. */
function useServer() {
  const [state, setState] = useState<"checking" | "waking" | "ok" | "failed">("checking");
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    const ctl = new AbortController();
    let settled = false;
    const finish = (s: "ok" | "failed") => {
      settled = true;
      clearTimeout(slow);
      clearTimeout(limit);
      setState(s);
    };
    const slow = setTimeout(() => !settled && setState("waking"), WAKE_AFTER_MS);
    const limit = setTimeout(() => {
      if (!settled) {
        finish("failed");
        ctl.abort();
      }
    }, GIVE_UP_MS);
    (async () => {
      while (!settled) {
        try {
          if (await health(ctl.signal)) return finish("ok");
        } catch {
          if (ctl.signal.aborted) return;
        }
        await new Promise((r) => setTimeout(r, 2_000)); // gateway errors while the replica starts
      }
    })();
    return () => {
      settled = true;
      clearTimeout(slow);
      clearTimeout(limit);
      ctl.abort();
    };
  }, [attempt]);
  const retry = useCallback(() => {
    setState("checking");
    setAttempt((a) => a + 1);
  }, []);
  return { state, retry };
}

function Shell() {
  const [turns, setTurns] = useState<TurnState[]>([]);
  const [chatId, setChatId] = useState(newId);
  const [history, setHistory] = useState(loadHistory);
  const [open, setOpen] = useState<{ turnId: number; n: number } | null>(null);
  const [rail, setRail] = useState(loadRail);
  const [menu, setMenu] = useState(false); // sidebar below 1024 px (DESIGN.md)
  const [said, setSaid] = useState(""); // the status region: events only
  const nextId = useRef(1);
  const thread = useRef<HTMLDivElement>(null);
  const opener = useRef<Element | null>(null);
  const inflight = useRef(new Set<AbortController>());
  const server = useServer();

  const update = (id: number, patch: (t: TurnState) => Partial<TurnState>) =>
    setTurns((ts) => ts.map((x) => (x.id === id ? { ...x, ...patch(x) } : x)));

  const run = async (id: number, question: string, chat: string) => {
    const started = Date.now();
    const askedAt = new Date(started).toISOString();
    update(id, () => ({ status: "loading", draft: "", steps: [], retryAfter: undefined }));
    setSaid(t.announce.asked);
    const ctl = new AbortController();
    inflight.current.add(ctl);
    try {
      const response = await askStream(
        question,
        {
          token: (text) => update(id, (x) => ({ status: "streaming", draft: x.draft + text })),
          retry: () => update(id, () => ({ draft: "" })),
          step: (e) => {
            update(id, (x) => ({ steps: reduceSteps(x.steps, e) }));
            const say = e.event === "step_start" && stepAnnouncement({ ...e.data, status: "running" });
            if (say) setSaid(say);
          },
        },
        ctl.signal,
      );
      const seconds = Math.max(1, Math.round((Date.now() - started) / 1000));
      const steps = fromResponse((response as Partial<AgentResponse>).steps);
      update(id, () => ({ status: "done", response, seconds, steps }));
      setSaid(t.announce.done);
      setHistory((h) => {
        const before = h.find((c) => c.id === chat)?.turns ?? [];
        const turn = { question, askedAt, seconds, response };
        return upsert(h, { id: chat, name: nameOf(before[0]?.question ?? question), turns: [...before, turn] });
      });
    } catch (e) {
      if (ctl.signal.aborted) return; // the conversation was left
      // 503 "busy" also sends Retry-After: only a 429 is "asking too fast"
      const limited = e instanceof ApiError && e.status === 429;
      update(id, () => ({ status: "error", retryAfter: limited ? (e.retryAfter ?? 60) : undefined }));
      setSaid(""); // the error box is an alert itself
    } finally {
      inflight.current.delete(ctl);
    }
  };

  useEffect(() => saveHistory(history), [history]);
  // another tab changed the list: take it over, or this tab's next save undoes it
  useEffect(() => {
    const other = (e: StorageEvent) => e.key === HISTORY_KEY && setHistory(loadHistory());
    window.addEventListener("storage", other);
    return () => window.removeEventListener("storage", other);
  }, []);
  useEffect(() => {
    try {
      localStorage.setItem(RAIL_KEY, rail ? "1" : "0");
    } catch {
      // blocked storage: the choice lasts for this tab
    }
  }, [rail]);

  // a new question, or a reopened conversation: show its end
  const last = turns.at(-1)?.id;
  useEffect(() => {
    if (last !== undefined && thread.current) thread.current.scrollTop = thread.current.scrollHeight;
  }, [last]);

  const ask = (question: string) => {
    const id = nextId.current++;
    setTurns((ts) => [...ts, { id, question, status: "loading", draft: "", steps: [] }]);
    void run(id, question, chatId);
  };

  /** Leaves the current conversation for `c`, or for a new one. */
  const goTo = (c?: Conversation) => {
    if (c?.id === chatId) return setMenu(false); // already here: keep a running ask
    inflight.current.forEach((x) => x.abort()); // frees the server slot
    setChatId(c?.id ?? newId());
    setTurns(
      (c?.turns ?? []).map((x) => ({
        question: x.question,
        response: x.response,
        seconds: x.seconds,
        oldDay: localDay(x.askedAt) === localDay(new Date()) ? undefined : localDay(x.askedAt),
        id: nextId.current++,
        status: "done",
        draft: "",
        steps: fromResponse((x.response as Partial<AgentResponse>).steps),
      })),
    );
    setOpen(null);
    setMenu(false);
    setSaid("");
  };

  const show = (turnId: number, n: number) => {
    opener.current = document.activeElement;
    setOpen({ turnId, n });
  };
  const close = useCallback(() => {
    setOpen(null);
    if (opener.current instanceof HTMLElement) opener.current.focus();
  }, []);

  useEffect(() => {
    if (!menu) return;
    const esc = (e: KeyboardEvent) => e.key === "Escape" && setMenu(false);
    document.addEventListener("keydown", esc);
    return () => document.removeEventListener("keydown", esc);
  }, [menu]);

  const openTurn = open && turns.find((x) => x.id === open.turnId);
  const empty = turns.length === 0;
  const name = history.find((c) => c.id === chatId)?.name ?? (empty ? "" : nameOf(turns[0].question));

  return (
    <div className="flex h-dvh overflow-hidden">
      <p role="status" className="sr-only">{said}</p>
      {menu && <div aria-hidden="true" onClick={() => setMenu(false)} className="fixed inset-0 z-20 bg-ink/40 lg:hidden" />}
      <div
        id="sidebar"
        className={`${menu ? "fixed inset-y-0 left-0 z-30 shadow-lg" : "hidden"} flex-none lg:static lg:block lg:shadow-none`}
      >
        <Sidebar
          rail={rail && !menu}
          history={history}
          currentId={chatId}
          onRail={setRail}
          onNew={() => goTo()}
          onOpen={goTo}
          onRename={(id, to) => setHistory((h) => h.map((c) => (c.id === id ? { ...c, name: to } : c)))}
          onDelete={(id) => {
            setHistory((h) => h.filter((c) => c.id !== id));
            if (id === chatId) goTo();
          }}
        />
      </div>
      <main className="flex min-w-0 flex-1 flex-col">
        <header className={`flex min-h-14 flex-none items-center gap-2 px-4 sm:px-6 ${empty ? "lg:hidden" : ""}`}>
          <button
            type="button"
            aria-label={menu ? t.closeMenu : t.menu}
            aria-expanded={menu}
            aria-controls="sidebar"
            onClick={() => setMenu((m) => !m)}
            className="-ml-2 size-11 flex-none rounded-lg text-xl leading-none text-primary lg:hidden"
          >
            ☰
          </button>
          {empty ? (
            <span className="font-semibold text-primary">{t.brand}</span>
          ) : (
            <h1 className="truncate font-medium">{name}</h1>
          )}
        </header>
        {(server.state === "waking" || server.state === "failed") && (
          <div role="status" className="flex-none border-y border-line bg-warn-bg px-6 py-2 text-table text-warn">
            {server.state === "waking" ? (
              t.waking
            ) : (
              <>
                {t.wakeFailed}{" "}
                <button type="button" onClick={server.retry} className="ml-1 font-medium underline">
                  {t.retry}
                </button>
              </>
            )}
          </div>
        )}
        {/* the box keeps its place in the tree, so moving it down keeps its focus */}
        <div className={`flex min-h-0 flex-1 flex-col ${empty ? "justify-center pb-[12vh]" : ""}`}>
          <div ref={thread} className={empty ? "" : "min-h-0 flex-1 overflow-y-auto [container-type:size]"}>
            {empty ? (
              <div className="px-4 pb-4 text-center">
                <h1 className="text-[1.75rem] leading-[1.3] font-semibold text-primary">{t.greeting}</h1>
                <p className="mt-2 text-table text-muted">{t.scopeNote}</p>
              </div>
            ) : (
              <div className="mx-auto max-w-[816px] px-4 pt-4 sm:px-6">
                {turns.map((turn) => (
                  <Turn
                    key={turn.id}
                    turn={turn}
                    active={open?.turnId === turn.id ? open.n : undefined}
                    onOpen={show}
                    onRetry={(x) => void run(x.id, x.question, chatId)}
                  />
                ))}
              </div>
            )}
          </div>
          <Composer onAsk={ask} />
        </div>
      </main>
      {open && openTurn?.response && (
        <SourcesPanel
          citations={openTurn.response.citations}
          others={otherPenalties(openTurn.response, open.n)}
          n={open.n}
          onSelect={(n) => setOpen({ turnId: open.turnId, n })}
          onClose={close}
        />
      )}
    </div>
  );
}

const queryClient = new QueryClient();

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <Shell />
    </QueryClientProvider>
  );
}
