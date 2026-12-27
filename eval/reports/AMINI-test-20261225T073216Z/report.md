# Eval report AMINI-test-20261225T073216Z

- config: AMINI
- split: test
- commit: 6c1a1202ed1283bc6f2260bcabde300b88926c3e
- dirty: False
- driver: draft-mini
- writer: None
- chat_model: answer-main
- agent_prompt_version: agent-v4
- qu_prompt_version: qu-v2
- prefill_date: True
- force_finish: True
- refuse_below: 0.5
- rerank_pool: 10
- budget_steps: 8
- repeat: 1
- dataset: eval/data/luatgt-temporalqa-v3.jsonl
- dataset_sha256: 39a3f80e669a0306c588ea290aee5ddb540eeb5279320bbb7da7c50ac21bf2a6
- current: 2026-12-23
- resamples: 1000
- seed: 0
- system: {'router_accuracy': 1.0, 'agent_questions': 53, 'fallback_rate': 0.05660377358490566, 'fallback_reasons': {'rejected': 3}, 'infra_errors': 0, 'forced_finish_share': 0.16981132075471697, 'blocked_numbers': 11, 'tool_steps_mean': 4.69811320754717, 'tool_errors': 11, 'failure_classes': {'gold_not_in_candidates': 1, 'not_picked': 4, 'finish_rejected': 2}, 'usd_total': 0.8881, 'usd_per_agent_question': 0.0066, 'latency': {'fast': {'p50': 4.59, 'p95': 9.118, 'n': 92}, 'agent': {'p50': 15.214, 'p95': 31.944, 'n': 53}}, 'agent_stages_mean': {'llm': 8.691, 'tool': 5.535, 'check': 0.003, 'fallback': 0.509}}

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | total_fine_accuracy | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.97 [0.91, 1.00] n=35 | 0.76 [0.66, 0.86] n=35 | 0.94 [0.86, 1.00] n=35 | 1.00 [1.00, 1.00] n=35 | 0.94 [0.86, 1.00] n=35 | 0.94 [0.86, 1.00] n=35 | 0.90 [0.80, 0.97] n=35 | 1.00 [1.00, 1.00] n=35 | - | - | - | - |
| B | 1.00 [1.00, 1.00] n=28 | 0.80 [0.68, 0.91] n=28 | 0.93 [0.82, 1.00] n=28 | 1.00 [1.00, 1.00] n=28 | 0.96 [0.89, 1.00] n=28 | 0.96 [0.89, 1.00] n=28 | 0.90 [0.79, 0.98] n=28 | 1.00 [1.00, 1.00] n=28 | - | - | - | - |
| C | 0.77 [0.54, 1.00] n=13 | 0.78 [0.58, 0.96] n=13 | 0.81 [0.62, 1.00] n=13 | 1.00 [1.00, 1.00] n=13 | 1.00 [1.00, 1.00] n=1 | 1.00 [1.00, 1.00] n=1 | 0.50 [0.50, 0.50] n=1 | 0.40 [0.40, 0.40] n=1 | - | - | - | - |
| D | - | 0.89 [0.72, 1.00] n=18 | 0.89 [0.72, 1.00] n=18 | 1.00 [1.00, 1.00] n=18 | 1.00 [1.00, 1.00] n=18 | 1.00 [1.00, 1.00] n=18 | 0.94 [0.86, 1.00] n=18 | 1.00 [1.00, 1.00] n=18 | - | - | - | - |
| E | - | - | - | 1.00 [1.00, 1.00] n=11 | - | - | - | 1.00 [1.00, 1.00] n=4 | - | - | - | - |
| F | - | - | - | 0.97 [0.93, 1.00] n=40 | 0.75 [0.50, 1.00] n=2 | 0.75 [0.50, 1.00] n=2 | 1.00 [1.00, 1.00] n=2 | 1.00 [1.00, 1.00] n=2 | 0.80 [0.68, 0.93] n=40 | - | - | - |
| colloquial | 0.95 [0.85, 1.00] n=20 | 0.78 [0.65, 0.89] n=23 | 0.93 [0.83, 1.00] n=23 | 0.98 [0.93, 1.00] n=44 | 0.98 [0.93, 1.00] n=21 | 0.98 [0.93, 1.00] n=21 | 0.93 [0.83, 1.00] n=21 | 1.00 [1.00, 1.00] n=21 | 0.81 [0.62, 0.95] n=21 | - | - | - |
| all | 0.95 [0.89, 0.99] n=76 | 0.80 [0.73, 0.86] n=94 | 0.91 [0.85, 0.96] n=94 | 0.99 [0.98, 1.00] n=145 | 0.96 [0.91, 0.99] n=84 | 0.96 [0.91, 0.99] n=84 | 0.91 [0.86, 0.96] n=84 | 0.99 [0.98, 1.00] n=88 | 0.80 [0.68, 0.93] n=40 | 0.92 [0.75, 1.00] n=145 | 1.00 [1.00, 1.00] n=145 | n=0 |
