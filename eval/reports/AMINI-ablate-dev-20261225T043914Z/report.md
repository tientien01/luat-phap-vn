# Eval report AMINI-ablate-dev-20261225T043914Z

- config: AMINI-ablate
- split: dev
- commit: 81e5424488ae6036d4e6a01e01e7c9bae16940e6
- dirty: False
- driver: draft-mini
- writer: None
- chat_model: answer-main
- agent_prompt_version: agent-v4
- qu_prompt_version: qu-v2
- prefill_date: False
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
- system: {'router_accuracy': 1.0, 'agent_questions': 67, 'fallback_rate': 0.13432835820895522, 'fallback_reasons': {'rejected': 8, 'steps': 1}, 'infra_errors': 0, 'forced_finish_share': 0.29850746268656714, 'blocked_numbers': 14, 'tool_steps_mean': 5.8059701492537314, 'tool_errors': 21, 'failure_classes': {'finish_rejected': 2, 'not_picked': 4}, 'usd_total': 0.2766, 'usd_per_agent_question': 0.00413, 'latency': {'fast': None, 'agent': {'p50': 9.104, 'p95': 14.269, 'n': 67}}, 'agent_stages_mean': {'llm': 8.675, 'tool': 0.48, 'check': 0.002, 'fallback': 0.014}}
- consistency: {'pass^1': 0.8209, 'pass^2': 0.7463, 'pass^3': 0.7015}

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | total_fine_accuracy | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | - | - | - | - | - | - | - | - | - | - | - | - |
| B | - | - | - | - | - | - | - | - | - | - | - | - |
| C | 0.89 [0.74, 1.00] n=27 | 0.93 [0.84, 0.99] n=27 | 0.96 [0.91, 1.00] n=27 | 1.00 [1.00, 1.00] n=27 | 0.93 [0.79, 1.00] n=7 | 1.00 [1.00, 1.00] n=7 | 0.86 [0.71, 1.00] n=7 | 0.34 [0.24, 0.44] n=7 | - | - | - | - |
| D | - | - | - | - | - | - | - | - | - | - | - | - |
| E | - | - | - | - | - | - | - | - | - | - | - | - |
| F | - | - | - | 0.97 [0.93, 1.00] n=40 | 0.75 [0.50, 1.00] n=2 | 0.75 [0.50, 1.00] n=2 | 1.00 [1.00, 1.00] n=2 | 1.00 [1.00, 1.00] n=2 | 0.80 [0.68, 0.90] n=40 | - | - | - |
| colloquial | 1.00 [1.00, 1.00] n=6 | 0.94 [0.83, 1.00] n=6 | 1.00 [1.00, 1.00] n=6 | 0.96 [0.89, 1.00] n=27 | 0.88 [0.62, 1.00] n=4 | 0.88 [0.62, 1.00] n=4 | 1.00 [1.00, 1.00] n=4 | 0.42 [0.15, 0.80] n=4 | 0.76 [0.57, 0.90] n=21 | - | - | - |
| all | 0.89 [0.74, 1.00] n=27 | 0.93 [0.84, 0.99] n=27 | 0.96 [0.91, 1.00] n=27 | 0.99 [0.96, 1.00] n=67 | 0.89 [0.72, 1.00] n=9 | 0.94 [0.83, 1.00] n=9 | 0.89 [0.72, 1.00] n=9 | 0.49 [0.31, 0.70] n=9 | 0.80 [0.68, 0.90] n=40 | 0.00 [0.00, 0.00] n=67 | - n=67 | n=0 |
