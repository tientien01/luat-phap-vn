# Eval report AMINI-dev-20261224T160602Z

- config: AMINI
- split: dev
- commit: 0d9140db2993e42f43ae9b5753c89b65a4be0f6f
- dirty: True
- driver: draft-mini
- writer: None
- chat_model: answer-main
- agent_prompt_version: agent-v5
- qu_prompt_version: qu-v2
- prefill_date: True
- force_finish: True
- repeat: 1
- dataset: eval/data/luatgt-temporalqa-v3.jsonl
- dataset_sha256: 39a3f80e669a0306c588ea290aee5ddb540eeb5279320bbb7da7c50ac21bf2a6
- current: 2026-12-23
- resamples: 1000
- seed: 0
- system: {'router_accuracy': 1.0, 'agent_questions': 67, 'fallback_rate': 0.11940298507462686, 'fallback_reasons': {'rejected': 6, 'steps': 2}, 'infra_errors': 0, 'forced_finish_share': 0.2835820895522388, 'blocked_numbers': 15, 'tool_steps_mean': 5.597014925373134, 'tool_errors': 21, 'failure_classes': {'gold_not_in_candidates': 1, 'not_picked': 4, 'finish_rejected': 3}, 'usd_total': 0.3168, 'usd_per_agent_question': 0.00473, 'latency': {'fast': None, 'agent': {'p50': 9.821, 'p95': 17.539, 'n': 67}}, 'agent_stages_mean': {'llm': 8.623, 'tool': 1.208, 'check': 0.003, 'fallback': 0.158}}

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | total_fine_accuracy | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | - | - | - | - | - | - | - | - | - | - | - | - |
| B | - | - | - | - | - | - | - | - | - | - | - | - |
| C | 0.78 [0.59, 0.93] n=27 | 0.92 [0.84, 0.99] n=27 | 0.98 [0.94, 1.00] n=27 | 1.00 [1.00, 1.00] n=27 | 1.00 [1.00, 1.00] n=5 | 1.00 [1.00, 1.00] n=5 | 0.90 [0.70, 1.00] n=5 | 0.30 [0.22, 0.38] n=5 | - | - | - | - |
| D | - | - | - | - | - | - | - | - | - | - | - | - |
| E | - | - | - | - | - | - | - | - | - | - | - | - |
| F | - | - | - | 0.95 [0.88, 1.00] n=40 | 0.61 [0.33, 1.00] n=3 | 0.72 [0.50, 1.00] n=3 | 1.00 [1.00, 1.00] n=3 | 1.00 [1.00, 1.00] n=3 | 0.75 [0.60, 0.88] n=40 | - | - | - |
| colloquial | 0.83 [0.50, 1.00] n=6 | 0.89 [0.67, 1.00] n=6 | 1.00 [1.00, 1.00] n=6 | 0.93 [0.81, 1.00] n=27 | 0.61 [0.33, 1.00] n=3 | 0.72 [0.50, 1.00] n=3 | 1.00 [1.00, 1.00] n=3 | 0.80 [0.40, 1.00] n=3 | 0.71 [0.52, 0.90] n=21 | - | - | - |
| all | 0.78 [0.59, 0.93] n=27 | 0.92 [0.84, 0.99] n=27 | 0.98 [0.94, 1.00] n=27 | 0.97 [0.93, 1.00] n=67 | 0.85 [0.67, 1.00] n=8 | 0.90 [0.77, 1.00] n=8 | 0.94 [0.81, 1.00] n=8 | 0.56 [0.34, 0.80] n=8 | 0.75 [0.60, 0.88] n=40 | 0.00 [0.00, 0.00] n=67 | - n=67 | n=0 |
