# API & UI

> Part of [SPEC](../../SPEC.md). Section numbers (§) are global across the spec.

## 9. API

```
POST /api/ask
  body: { "question": str, "as_of": "YYYY-MM-DD" | null, "stream": bool }
  resp: { "answer": str, "as_of_used": date, "as_of_until": date | null, "intent": str,
          "citations": [{ "provision_id", "document_title", "path", "content", "valid_from", "valid_to" }],
          "structured": [ violation... ] | null,
          "confidence": "high" | "low", "trace_id": str }

GET  /api/provisions/{provision_id}/history     → versions over time
GET  /api/violations?vehicle_type=&tag=&as_of=   → structured lookup
POST /api/feedback  { trace_id, rating, comment }
GET  /api/health

POST /api/agent                                   (M9a, §17)
  body: { "messages": [{ "role": "user", "content": str }], "stream": bool }
  resp: as /api/ask, plus "route": "agent" | "fallback", "summary": str (the prose the UI shows),
        "rows": [per-violation or per-period row, with "behavior_text", "name", "vehicle_type" and "other_penalties"],
        "total": { "fine_min", "fine_max", "points" } | null, "steps": [{ "tool", "args", "status", "ms" }]
  stream: SSE events step_start / step_end (tool, status) before token / done

/mcp                                              (M9a, §17.5) MCP Streamable HTTP, read-only
```

`/api/ask` routes `multi_violation` and `compare_over_time` intents to the agent and returns the agent response shape; other intents keep the fast path (§17.2).

`answer` is always the full text: `summary` plus one line per row that code writes from the records when there are several rows. The evaluation (§11) reads `answer`.

In a row, `name` is a short label written by the model ("Vượt đèn đỏ"), since behavior texts run to several lines. It is null when it holds an amount or a year, or when names and rows differ in number; the UI then shows `behavior_text`. Every other value of a row comes from the violation record; `other_penalties` holds the verbatim sentences on further sanctions and remedial measures (Q13, Q15, 2026-12-26).

## 10. UI
User decisions of the 2026-12-25 interview unless noted.

- The app is shown as **"Rành Luật"**. The first screen says "Chào bạn, bạn cần tra luật gì?", with a small temporary note that only road traffic law is covered for now, and no example questions.
- Question box only; no date picker (user decision 2026-12-05): the violation date comes from the question (default: today; a comparison question with no date covers the earliest corpus date to today, US-03 AC3). An answer about today shows no date; an answer about another time names the applied date or period (`as_of_used`, `as_of_until`) in its text. To use another date, the user asks again with it.
- Questions and answers stack as a thread, each answered independently (the API keeps no conversation context until M9b). "Recent" keeps the 30 latest conversations with their answers, in the browser only; the user can rename, delete and reopen one without a new ask.
- Streaming answer; clickable citations `[1]` → side panel with verbatim text + document path.
- **Answer layout:** one record: prose only. Several records: prose, then a table. Several periods: prose, then a list in date order (US-03). The prose does not repeat the rows; row values come from the records, never from the LLM; only a row's short name is the model's label (§9).
- **Other sanctions** (confiscation, forced repair, …): when a row has any, one line under the table points to its source; the source panel shows the sentences verbatim. The line says "có thể", since many apply only under a condition.
- **Tone:** on the agent path, follows the user's, polite by default; the fast path is always neutral and polite, since its tone prompts lowered accuracy and refusals on dev (Q14, 2026-12-26). The legal content is the same in every tone; no swearing, and no jokes about accidents or injuries.
- Always visible under the question box: *"For reference only, not legal advice."* (shown in Vietnamese in the UI).
- Feedback: helpful is sent at once; not helpful opens an optional comment.
- Cold-start state: "Waking up the server, this may take up to a minute…" when the API is slow to respond.
- UI language: Vietnamese.
- **Agent path** (M9a): status line and steps, status announcements, per-violation table with total (§17.6).
