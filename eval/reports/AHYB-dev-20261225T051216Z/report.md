# Eval report AHYB-dev-20261225T051216Z

- config: AHYB
- split: dev
- commit: 81e5424488ae6036d4e6a01e01e7c9bae16940e6
- dirty: False
- driver: draft-mini
- writer: answer-main
- chat_model: answer-main
- agent_prompt_version: agent-v4
- qu_prompt_version: qu-v2
- prefill_date: True
- force_finish: True
- refuse_below: 0.5
- rerank_pool: 10
- budget_steps: 8
- repeat: 3
- dataset: eval/data/luatgt-temporalqa-v3.jsonl
- dataset_sha256: 39a3f80e669a0306c588ea290aee5ddb540eeb5279320bbb7da7c50ac21bf2a6
- current: 2026-12-23
- resamples: 1000
- seed: 0
- system: {'router_accuracy': 0.9681274900398407, 'agent_questions': 75, 'fallback_rate': 0.09333333333333334, 'fallback_reasons': {'rejected': 6, 'tokens': 1}, 'infra_errors': 0, 'forced_finish_share': 1.0, 'blocked_numbers': 9, 'tool_steps_mean': 5.133333333333334, 'tool_errors': 19, 'failure_classes': {'gold_not_in_candidates': 1, 'not_picked': 3, 'fallback': 1}, 'usd_total': 1.1469, 'usd_per_agent_question': 0.01529, 'latency': {'fast': {'p50': 0.079, 'p95': 0.155, 'n': 176}, 'agent': {'p50': 5.092, 'p95': 8.824, 'n': 75}}, 'agent_stages_mean': {'llm': 6.167, 'tool': 0.06, 'check': 0.002, 'fallback': 0.014}}
- consistency: {'pass^1': 0.8222, 'pass^2': 0.7644, 'pass^3': 0.72}

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | total_fine_accuracy | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.97 [0.93, 1.00] n=71 | 0.78 [0.72, 0.84] n=71 | 0.99 [0.96, 1.00] n=71 | 1.00 [1.00, 1.00] n=71 | 1.00 [1.00, 1.00] n=67 | 1.00 [1.00, 1.00] n=67 | 0.97 [0.94, 0.99] n=67 | 1.00 [1.00, 1.00] n=67 | - | - | - | - |
| B | 0.93 [0.86, 0.98] n=57 | 0.74 [0.65, 0.82] n=57 | 0.95 [0.88, 1.00] n=57 | 1.00 [1.00, 1.00] n=57 | 1.00 [1.00, 1.00] n=53 | 1.00 [1.00, 1.00] n=53 | 0.96 [0.92, 0.99] n=53 | 1.00 [1.00, 1.00] n=53 | - | - | - | - |
| C | 0.89 [0.74, 1.00] n=27 | 0.83 [0.70, 0.94] n=27 | 0.93 [0.81, 1.00] n=27 | 1.00 [1.00, 1.00] n=27 | 1.00 [1.00, 1.00] n=6 | 1.00 [1.00, 1.00] n=6 | 0.75 [0.58, 0.92] n=6 | 0.33 [0.27, 0.38] n=6 | - | - | - | - |
| D | - | 0.89 [0.78, 0.98] n=34 | 0.89 [0.77, 0.97] n=35 | 0.97 [0.91, 1.00] n=35 | 0.94 [0.86, 1.00] n=35 | 0.94 [0.86, 1.00] n=35 | 0.91 [0.83, 0.99] n=35 | 1.00 [1.00, 1.00] n=34 | - | - | - | - |
| E | - | - | - | 1.00 [1.00, 1.00] n=21 | - | - | - | 1.00 [1.00, 1.00] n=12 | - | - | - | - |
| F | - | - | - | 0.97 [0.93, 1.00] n=40 | 0.50 [0.50, 0.50] n=1 | 0.50 [0.50, 0.50] n=1 | 1.00 [1.00, 1.00] n=1 | 1.00 [1.00, 1.00] n=1 | 0.82 [0.70, 0.93] n=40 | - | - | - |
| colloquial | 0.97 [0.90, 1.00] n=30 | 0.81 [0.72, 0.90] n=36 | 0.97 [0.92, 1.00] n=36 | 0.98 [0.95, 1.00] n=64 | 0.98 [0.95, 1.00] n=31 | 0.98 [0.95, 1.00] n=31 | 0.97 [0.92, 1.00] n=31 | 1.00 [1.00, 1.00] n=38 | 0.81 [0.62, 0.95] n=21 | - | - | - |
| all | 0.94 [0.90, 0.97] n=155 | 0.79 [0.75, 0.83] n=189 | 0.95 [0.92, 0.98] n=190 | 0.99 [0.98, 1.00] n=251 | 0.98 [0.96, 1.00] n=162 | 0.98 [0.96, 1.00] n=162 | 0.95 [0.92, 0.97] n=162 | 0.98 [0.96, 0.99] n=173 | 0.82 [0.70, 0.93] n=40 | 0.91 [0.78, 1.00] n=251 | 1.00 [1.00, 1.00] n=251 | n=0 |
