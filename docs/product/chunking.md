# Document Structure & Chunking

> Part of [SPEC](../../SPEC.md). Section numbers (§) are global across the spec.

## 5. Document Structure & Chunking

### 5.1. Penalty decree structure
Typical Article in a penalty decree:
```
Điều 6. Xử phạt người điều khiển xe mô tô, xe gắn máy ... vi phạm quy tắc giao thông đường bộ
  1. Phạt tiền từ X đồng đến Y đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
     a) Behavior A;
     b) Behavior B;
  ...
  N. Ngoài việc bị phạt tiền, ... còn bị áp dụng các hình thức xử phạt bổ sung sau đây:
     a) Thực hiện hành vi quy định tại điểm b khoản 1 ... bị tước quyền sử dụng giấy phép lái xe từ ... tháng đến ... tháng;
  M. ... còn bị trừ điểm giấy phép lái xe như sau:   (since Decree 168/2024)
     a) Thực hiện hành vi quy định tại ... bị trừ ... điểm giấy phép lái xe;
```

→ **Fine amount lives in the parent clause, behavior in the child point, while additional penalties and point deductions live in other clauses that reference back.**

### 5.2. Strategy
1. **Chunk unit = Point** (one violation behavior), context-enriched:
   ```
   [Decree 168/2024/NĐ-CP > Article 7 (motorbike riders...) > Clause 7 > Point c]
   Fine: VND ... to ...
   Behavior: Failing to obey traffic light signals.
   Additional penalty: ...   (resolved from references)
   License points deducted: ...  (resolved from references)
   Valid: 2025-01-01 → present
   ```
2. For laws (non-penalty documents): chunk unit = **Article**; Articles longer than ~800 tokens are split by Clause with a context header.
3. **Internal reference resolution:** parse phrases like "hành vi quy định tại điểm b khoản 1 Điều này", "khoản 2 Điều 5 Nghị định này" into edges in the `references_` table.

### 5.3. Structured violations
Extract a record from each Point-level chunk of a penalty decree:

| Field | Example |
|---|---|
| `vehicle_type` | `motorbike` \| `car` \| `bicycle` \| `pedestrian` \| `tractor` \| ... |
| `behavior_text` | Verbatim behavior text |
| `behavior_tags` | `["red_light", "signal"]` |
| `fine_min`, `fine_max` | Integer (VND) |
| `license_suspension` | `{min_months, max_months}` or null |
| `points_deducted` | Integer or null |
| `other_penalties` | Vehicle confiscation, ... |
| `provision_version_id` | FK |

Method: rule-based for amounts and references (highly regular structure), LLM for `behavior_tags`, with **cross-checking** (any amount returned by the LLM must appear verbatim in the source text).

Benefit: "how much is the fine" questions are answered via **structured lookup** (exact numbers), while text RAG provides explanation and citations.

### 5.4. Parser validation & coverage (v1, required)
Regex parsing is the default (legal text is highly formulaic; corpus is ~10 documents), but silent errors are unacceptable. Strategy: **regex → validation → manual review**; LLM fallback only for leftovers in v2.

Regex is expected to struggle with: list/nested references ("các điểm a, b và đ khoản 2; khoản 3 Điều 5"), cross-document references, exclusions ("trừ ..."), multi-command amendments, and formatting noise. Mitigations: Unicode NFC normalization and line re-joining before parsing; a small hand-written reference parser (tokenizer + grammar) instead of one large regex; a name → `document_id` alias table for cross-document references.

Invariant checks (`ingest/validate.py`, run after every ingest step):

| Group | Checks |
|---|---|
| Structure | Article numbers contiguous and match the table of contents; Clauses 1..N contiguous; Points follow Vietnamese order (a, b, c, d, đ, e, ...) |
| Numeric | `fine_min < fine_max`; amounts within plausible range; fine brackets non-decreasing across clauses within an Article (warning, not error) |
| References | Every reference resolves to an existing provision; no reference cycles |
| Temporal | `valid_from < valid_to`; for any date, each provision has **at most one** valid version; no gaps inside a document's validity |
| Consolidation | Every amendment command targets an existing provision in the amended document |
| Extraction | Every number produced by the LLM appears verbatim in the source text |

Failures are written to `data/manual_review/` with the failing check and reason; nothing is silently dropped.

Coverage report (`data/reports/ingest_<date>.json`), per document:
- provisions parsed / structural checks passed (%)
- references resolved automatically (%)
- amendments applied automatically (%)
- violations extracted with all required fields (%)

Precision: a manual spot-check of 50 random records per run against the source text; result recorded in the report.
CI fails if coverage drops below the last accepted baseline.

### 5.5. Rule–sanction linking (stretch goal, after M5)

> Dropped 2026-12-09, not built (decision 0002). The design below is kept for reference.
Laws state **rules** ("motorbike riders must wear helmets"); penalty decrees state **sanctions** ("not wearing a helmet: fine X–Y"). Complete answers cite both. Decrees usually do not cite the law article per behavior, so links are **inferred**:

```
for each violation:
  1. candidate law Articles = top-5 by embedding similarity,
     restricted to laws valid in the same period
     (Decree 100/2019 ↔ Road Traffic Law 2008; Decree 168/2024 ↔ Traffic Order & Safety Law 2024)
  2. LLM judge: "Does this behavior violate the rule in this Article?" → yes/no + confidence
  3. high confidence → store; medium → manual review; low → discard
  4. store in references_ with ref_type = 'sanctions_rule', confidence, verified flag
```

Scope for the first iteration: the **~50 most common behaviors** (red light, alcohol, helmet, speed, lane, phone use, ...), 100% manually verified. Expand only after measuring link precision.

Query time: reference expansion (§7.2 step 3) follows `sanctions_rule` in both directions: violation → rule, rule → violation. Answers are structured as **Rule** [law citation] + **Penalty** [decree citation].

Risk: wrong links produce plausible but incorrect answers → confidence threshold, `verified` flag (only verified links used in production), temporal consistency check (both ends valid at `as_of`).
