<!--
Draft for dev.to / Medium (plan M7 step 10). The user publishes it.
TODO(v2): numbers marked [v2] wait for the v2 test runs (plan step 6).
Every number here must match README.md and eval/reports/ before publishing.
-->

# The fine depends on the date: building a temporal RAG for Vietnamese traffic law

*Draft. Numbers marked [v2] are filled from the 300-question test runs.*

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

- [v2] 300 Vietnamese questions in five groups: current fines, point-in-time
  (the answer differs from today's), cross-period comparisons, rules and
  concepts, and traps the system must refuse.
- LLM-drafted from the provisions, 100% human-reviewed; ~20% written by hand
  in spoken Vietnamese ("vượt đèn đỏ", "bị thổi phạt") so the questions do
  not copy the legal wording.
- Split dev/test by provision family: no clause appears in both.
- Public on HuggingFace: `tientien123/LuatGT-TemporalQA` (CC BY 4.0).

## The ablation

Each configuration adds one step to the one before (B1 naive RAG → E1 point
chunks → E2 hybrid BM25 + dense → E3 date filter → … → E10 served system).

Headline on the v1 test split (62 questions), point-in-time questions
(group B, n=17) and temporal precision over all questions:

| | Group B fine accuracy | Temporal precision |
|---|---|---|
| B1 naive RAG | 0.29 [0.12, 0.53] | 0.45 [0.40, 0.51] |
| E3 + date filter | 0.94 [0.82, 1.00] | 0.91 [0.86, 0.96] |

[v2] Replace with the v2 test numbers for B0, B1, E3, E5, E10.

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
the dev set, no slice got worse and wrong refusals disappeared (refusal
precision 0.92 → 1.00). Scoring both and taking the max looked safer but
lost on cross-period questions, so the measurement picked the simpler one.

## Running it

- Azure Container Apps (scale to zero), PostgreSQL + pgvector, Static Web
  Apps, Azure OpenAI; ONNX int8 embedder and reranker on CPU.
- A 117-question eval run of the full system costs about $0.67 in tokens.
- Honest limits: warm answers take ~14 s (p50), two chat calls plus a CPU
  reranker; a cold start takes ~42 s.

## What I would do next

- Faithfulness / LLM-as-judge metrics calibrated on human grades (not
  measured yet).
- Cut latency: one chat call, or a smaller reranker.

## Links

- Code: https://github.com/tientien01/luat-phap-vn
- Dataset: https://huggingface.co/datasets/tientien123/LuatGT-TemporalQA
- Live demo: https://lively-mushroom-0601bd800.8.azurestaticapps.net
