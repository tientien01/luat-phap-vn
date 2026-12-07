import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useCallback, useEffect, useRef, useState } from "react";
import { Composer } from "./components/Composer";
import { Sidebar } from "./components/Sidebar";
import { SourcesPanel } from "./components/SourcesPanel";
import { Turn, type TurnState } from "./components/Turn";
import { ApiError, askStream, health } from "./lib/api";
import { t } from "./strings";

const RECENT_KEY = "luatgt.recent";
const WAKE_AFTER_MS = 3_000; // US-08
const GIVE_UP_MS = 60_000;

function loadRecent(): string[] {
  try {
    const v: unknown = JSON.parse(localStorage.getItem(RECENT_KEY) ?? "[]");
    return Array.isArray(v) ? v.filter((x): x is string => typeof x === "string").slice(0, 10) : [];
  } catch {
    return [];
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
  const [recent, setRecent] = useState(loadRecent);
  const [open, setOpen] = useState<{ turnId: number; n: number } | null>(null);
  const [menu, setMenu] = useState(false); // sidebar below 1024 px (DESIGN.md)
  const nextId = useRef(1);
  const server = useServer();

  const update = (id: number, patch: (t: TurnState) => Partial<TurnState>) =>
    setTurns((ts) => ts.map((x) => (x.id === id ? { ...x, ...patch(x) } : x)));

  const inflight = useRef(new Set<AbortController>());

  const run = async (id: number, question: string) => {
    update(id, () => ({ status: "loading", draft: "", retryAfter: undefined }));
    const ctl = new AbortController();
    inflight.current.add(ctl);
    try {
      const response = await askStream(
        question,
        {
          token: (text) => update(id, (x) => ({ status: "streaming", draft: x.draft + text })),
          retry: () => update(id, () => ({ draft: "" })),
        },
        ctl.signal,
      );
      update(id, () => ({ status: "done", response }));
    } catch (e) {
      if (ctl.signal.aborted) return; // "new chat" dropped this turn
      // 503 "busy" also sends Retry-After: only a 429 is "asking too fast"
      const limited = e instanceof ApiError && e.status === 429;
      update(id, () => ({ status: "error", retryAfter: limited ? (e.retryAfter ?? 60) : undefined }));
    } finally {
      inflight.current.delete(ctl);
    }
  };

  useEffect(() => {
    try {
      localStorage.setItem(RECENT_KEY, JSON.stringify(recent));
    } catch {
      // private mode or full quota: "Gần đây" just lasts for this tab
    }
  }, [recent]);

  const ask = (question: string) => {
    const id = nextId.current++;
    setTurns((ts) => [...ts, { id, question, status: "loading", draft: "" }]);
    setRecent((r) => [question, ...r.filter((x) => x !== question)].slice(0, 10));
    void run(id, question);
  };

  const close = useCallback(() => {
    setOpen((o) => {
      if (o) document.getElementById(`cite-${o.turnId}-${o.n}`)?.focus();
      return null;
    });
  }, []);

  const openTurn = open && turns.find((x) => x.id === open.turnId);

  return (
    <div className="grid h-full lg:grid-cols-[240px_minmax(0,1fr)_auto]">
      <div
        id="sidebar"
        className={`${menu ? "fixed inset-y-0 left-0 z-30 w-[240px] shadow-lg" : "hidden"} lg:static lg:block lg:shadow-none`}
      >
        <Sidebar
          recent={recent}
          onNew={() => {
            inflight.current.forEach((c) => c.abort()); // frees the server slot
            setTurns([]);
            setOpen(null);
            setMenu(false);
          }}
          onAsk={(q) => {
            setMenu(false);
            ask(q);
          }}
        />
      </div>
      <main className="flex min-h-full flex-col">
        {/* sticky: the disclaimer stays visible on a long thread (US-06 AC3) */}
        <header className="sticky top-0 z-10 flex items-start gap-3 border-b border-line bg-white px-6 pt-5 pb-3 lg:px-8">
          <button
            type="button"
            aria-label={t.menu}
            aria-expanded={menu}
            aria-controls="sidebar"
            onClick={() => setMenu((m) => !m)}
            className="-ml-1 rounded-md px-2 py-0.5 text-xl leading-none text-primary lg:hidden"
          >
            ☰
          </button>
          <div>
          <h1 className="text-base font-semibold">
            <span className="mr-2 text-primary lg:hidden">{t.brand}</span>
            {t.title}
          </h1>
          <p className="mt-0.5 text-[0.8125rem] text-muted">{t.disclaimer}</p>
          </div>
        </header>
        {(server.state === "waking" || server.state === "failed") && (
          <div role="status" className="border-b border-line bg-warn-bg px-8 py-2 text-sm text-warn">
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
        <div className="mx-auto w-full max-w-[720px] flex-1 px-6 py-8">
          {turns.length === 0 ? (
            <div className="mt-[12vh]">
              <p className="mb-4 text-muted">{t.intro}</p>
              <div className="flex flex-col items-start gap-2">
                {t.examples.map((q) => (
                  <button
                    key={q}
                    type="button"
                    onClick={() => ask(q)}
                    className="ease rounded-md border border-line px-3 py-1.5 text-left text-sm hover:border-primary hover:text-primary"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            turns.map((turn) => (
              <Turn
                key={turn.id}
                turn={turn}
                active={open?.turnId === turn.id ? open.n : undefined}
                onOpen={(turnId, n) => setOpen({ turnId, n })}
                onRetry={(x) => void run(x.id, x.question)}
              />
            ))
          )}
        </div>
        <Composer onAsk={ask} />
      </main>
      {open && openTurn?.response && (
        <SourcesPanel
          citations={openTurn.response.citations}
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
