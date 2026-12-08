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
```

## 10. UI
- Question box only; no date picker (user decision 2026-12-05): the violation date comes from the question (default: today; a comparison question with no date covers the earliest corpus date to today, US-03 AC3), and each answer shows **"Applied as of dd/MM/yyyy"** (`as_of_used`), or **"Applied from dd/MM/yyyy to dd/MM/yyyy"** when the period spans several days (`as_of_until`, M7). To use another date, the user asks again with it.
- Questions and answers stack as a thread on one page, each answered independently (the API keeps no conversation context; the UI says so). "Recent" lists past questions, stored in the browser only.
- Streaming answer; clickable citations `[1]` → side panel with verbatim text + document path.
- **Penalty card** (from structured lookup): fine, license suspension, points deducted.
- **Timeline view** for `compare_over_time`: same behavior's fine across Decree 46 → 100 (+123) → 168.
- Persistent banner: *"For reference only, not legal advice. Data updated as of ..."* (shown in Vietnamese in the UI).
- 👍/👎 + comment.
- Cold-start state: "Waking up the server, this may take up to a minute…" when the API is slow to respond.
- UI language: Vietnamese.
