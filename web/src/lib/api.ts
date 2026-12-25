import type { StepEvent } from "./agent";
import type { AskResponse } from "./citations";
import { readSSE } from "./sse";

export const API_BASE: string = import.meta.env.VITE_API_BASE ?? "";

export class ApiError extends Error {
  readonly status: number;
  readonly retryAfter?: number;
  constructor(status: number, retryAfter?: number) {
    super(`HTTP ${status}`);
    this.status = status;
    this.retryAfter = retryAfter;
  }
}

export async function askStream(
  question: string,
  on: { token: (text: string) => void; retry: () => void; step?: (e: StepEvent) => void },
  signal?: AbortSignal,
): Promise<AskResponse> {
  const res = await fetch(`${API_BASE}/api/ask`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, stream: true }),
    signal,
  });
  if (!res.ok || !res.body) {
    throw new ApiError(res.status, Number(res.headers.get("Retry-After")) || undefined);
  }
  for await (const { event, data } of readSSE(res.body)) {
    if (event === "token") on.token((data as { text: string }).text);
    else if (event === "retry") on.retry(); // the server regenerates: drop the draft
    else if (event === "step_start" || event === "step_end") on.step?.({ event, data } as StepEvent);
    else if (event === "done") return data as AskResponse;
    else if (event === "error") throw new ApiError(502);
  }
  throw new ApiError(0); // stream ended without done
}

export async function health(signal?: AbortSignal): Promise<boolean> {
  return (await fetch(`${API_BASE}/api/health`, { signal })).ok;
}

export async function sendFeedback(trace_id: string, rating: 1 | -1, comment?: string) {
  const res = await fetch(`${API_BASE}/api/feedback`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(comment ? { trace_id, rating, comment } : { trace_id, rating }),
  });
  if (!res.ok) throw new ApiError(res.status);
}
