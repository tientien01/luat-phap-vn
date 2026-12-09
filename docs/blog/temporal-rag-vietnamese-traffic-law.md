<!--
Draft for dev.to / Medium (plan M7 step 10). The user publishes it.
Every number here must match docs/results.md and eval/reports/ before publishing.
-->

# The fine depends on the date: building a temporal RAG for Vietnamese traffic law

## The question a normal RAG gets wrong

"I ran a red light on my motorbike in March 2024. How much is the fine?"

Vietnam replaced its traffic-fine decree on 2025-01-01: Decree 100/2019 gave
way to Decree 168/2024, with different amounts for many violations. Both
texts are online, both look authoritative, and both contain a paragraph
about red lights. A retrieval pipeline that ranks by similarity alone will
happily cite the 2025 fine for a 2024 violation. The answer reads well,
cites a real decree, and is wrong.

This post is about the system I built to get that right, and the benchmark I
built to prove it.

## Versioned provisions, not documents

<!-- TODO: one diagram: document → article/clause/point → versions with valid_from / valid_to -->

- The corpus is consolidated at the level of the *point* (Điểm) of a
  clause, each with a validity interval `[valid_from, valid_to)`.
- Amendments are applied as events, including staged effective dates
  inside one law.
- Every question is resolved to a date (`as_of`); retrieval only sees
  provisions valid on that date.

## The benchmark: LuatGT-TemporalQA

- 316 Vietnamese questions in five groups: current fines, point-in-time
  (the answer differs from today's), cross-period comparisons, rules and
  concepts, and traps the system must refuse.
- LLM-drafted from the provisions, 100% human-reviewed; 66 (21%) written by hand
  in spoken Vietnamese ("vượt đèn đỏ", "bị thổi phạt") so the questions do
  not copy the legal wording.
- Split dev 211 / test 105 by provision family: no clause appears in both.
- Public on HuggingFace: `tientien123/LuatGT-TemporalQA` (CC BY 4.0).

## The ablation

Each configuration adds one step to the one before (B1 naive RAG → E1 point
chunks → E2 hybrid BM25 + dense → E3 date filter → … → E11 served system).

Fine accuracy on the test split (105 questions; 95% bootstrap intervals):

| | All | B point-in-time (n=28) | C cross-period (n=13) | Colloquial (n=20) | Temporal precision |
|---|---|---|---|---|---|
| B0 no retrieval | 0.26 [0.17, 0.37] | 0.39 | 0.00 | 0.35 | – |
| B1 naive RAG | 0.34 [0.24, 0.45] | 0.29 | 0.00 | 0.25 | 0.32 |
| E3 + date filter | 0.87 [0.79, 0.93] | 0.89 | 0.69 | 0.60 | 0.95 |
| E5 + reranker | 0.89 [0.82, 0.96] | 0.89 | 0.62 | 0.80 | 0.94 |
| E11 served system | 0.93 [0.87, 0.99] | 0.93 | 0.92 | 0.90 | 0.92 |

The date filter is the step that matters: on point-in-time questions it
takes B1's 0.29 to 0.89 (paired difference +0.61 [+0.43, +0.79]). Only a third
of the passages the naive pipeline retrieves (temporal precision 0.32) are
valid on the question's date.

What did *not* help:

- Reference expansion (E4) lowered citation precision (−0.05): the model
  cited the referenced articles as well.
- Structured violation records (E6) lowered citation precision (−0.09)
  without changing accuracy.

## The bug that taught me the most

<!-- TODO: screenshot of the wrong and the right answer -->

"Xe máy vượt đèn đỏ" ("motorbike ran a red light") kept citing the wrong
point of Decree 168/2024. The query-understanding step already rewrote the
question into legal wording ("không chấp hành hiệu lệnh của đèn tín hiệu
giao thông"), and retrieval used the rewrite. But the cross-encoder
reranker still scored the *user's* words, and the right clause fell to rank
11–14 of 30 candidates.

Fix (E10): rerank against the rewrite. On 10 live probes, 8/10 → 10/10; on
the 117-question v1 dev set, no slice got worse and refusal precision went
0.92 → 1.00. That did not carry over to the test split: E11 still answers
"not found" on 3 test questions whose clause it had (refusal precision 0.79). Scoring both and taking the max looked safer but
lost on cross-period questions, so the measurement picked the simpler one.

## Comparisons with no date

"Mức phạt hiện nay và trước đây … thay đổi thế nào?" ("how has the fine
changed?") names no date, so the date step resolved it to today and the
filter threw away every older version. The model then said the old fine was
"not found", or invented one. Query understanding already labelled these
questions `compare_over_time`; E11 uses that label to widen the period to
the whole corpus when no date is given. Cross-period accuracy on test went
from 0.62 (E5) to 0.92, paired +0.31 [+0.08, +0.54].

Measuring it exposed a scoring bug too: the scorer demanded the periods
oldest first, while the model answered "today's fine is …, before that …".
The fixed scorer accepts both orders, and it changed no earlier score. It
checks the order of amounts, not which period each belongs to, so I read the
12 cross-period answers E11 got right on test: each states its periods
correctly.

## Running it

- Azure Container Apps (scale to zero), PostgreSQL + pgvector, Static Web
  Apps, Azure OpenAI; ONNX int8 embedder and reranker on CPU.
- A 117-question eval run of the full system costs about $0.67 in tokens;
  the 105-question test run of E11 used 239k prompt and 16k completion
  tokens.
- Honest limits: warm answers take ~14 s (p50), two chat calls plus a CPU
  reranker; a cold start takes ~42 s.

## What I would do next

- Faithfulness / LLM-as-judge metrics calibrated on human grades (not
  measured yet).
- Wrong "not found" answers: 3 of E11's 5 test errors had the right clause
  in context.
- Cut latency: one chat call, or a smaller reranker.

## Links

- Code: https://github.com/tientien01/luat-phap-vn
- Dataset: https://huggingface.co/datasets/tientien123/LuatGT-TemporalQA
- Live demo: https://lively-mushroom-0601bd800.8.azurestaticapps.net
