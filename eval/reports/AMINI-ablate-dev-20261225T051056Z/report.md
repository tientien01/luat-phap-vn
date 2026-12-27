# Eval report AMINI-ablate-dev-20261225T051056Z

- config: AMINI-ablate
- split: dev
- commit: 81e5424488ae6036d4e6a01e01e7c9bae16940e6
- dirty: False
- driver: draft-mini
- writer: None
- chat_model: answer-main
- agent_prompt_version: agent-v4
- qu_prompt_version: qu-v2
- prefill_date: True
- force_finish: False
- refuse_below: 0.5
- rerank_pool: 10
- budget_steps: 8
- repeat: 3
- dataset: eval/data/luatgt-temporalqa-v3.jsonl
- dataset_sha256: 39a3f80e669a0306c588ea290aee5ddb540eeb5279320bbb7da7c50ac21bf2a6
- current: 2026-12-23
- resamples: 1000
- seed: 0
- system: {'router_accuracy': 1.0, 'agent_questions': 67, 'fallback_rate': 0.19402985074626866, 'fallback_reasons': {'steps': 12, 'rejected': 1}, 'infra_errors': 0, 'forced_finish_share': 0.0, 'blocked_numbers': 4, 'tool_steps_mean': 5.2835820895522385, 'tool_errors': 18, 'failure_classes': {'gold_not_in_candidates': 1, 'not_picked': 3}, 'usd_total': 0.3544, 'usd_per_agent_question': 0.00529, 'latency': {'fast': None, 'agent': {'p50': 0.075, 'p95': 0.36, 'n': 67}}, 'agent_stages_mean': {'llm': 0.205, 'tool': 0.082, 'check': 0.002, 'fallback': 0.031}}
- consistency: {'pass^1': 0.8607, 'pass^2': 0.791, 'pass^3': 0.7313}

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | total_fine_accuracy | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | - | - | - | - | - | - | - | - | - | - | - | - |
| B | - | - | - | - | - | - | - | - | - | - | - | - |
| C | 0.93 [0.81, 1.00] n=27 | 0.84 [0.72, 0.94] n=27 | 0.96 [0.89, 1.00] n=27 | 1.00 [1.00, 1.00] n=27 | 1.00 [1.00, 1.00] n=13 | 1.00 [1.00, 1.00] n=13 | 0.88 [0.77, 1.00] n=13 | 0.28 [0.22, 0.34] n=13 | - | - | - | - |
| D | - | - | - | - | - | - | - | - | - | - | - | - |
| E | - | - | - | - | - | - | - | - | - | - | - | - |
| F | - | - | - | 1.00 [1.00, 1.00] n=40 | - | - | - | - | 0.85 [0.75, 0.95] n=40 | - | - | - |
| colloquial | 1.00 [1.00, 1.00] n=6 | 0.94 [0.83, 1.00] n=6 | 1.00 [1.00, 1.00] n=6 | 1.00 [1.00, 1.00] n=27 | 1.00 [1.00, 1.00] n=4 | 1.00 [1.00, 1.00] n=4 | 1.00 [1.00, 1.00] n=4 | 0.25 [0.15, 0.35] n=4 | 0.86 [0.71, 1.00] n=21 | - | - | - |
| all | 0.93 [0.81, 1.00] n=27 | 0.84 [0.72, 0.94] n=27 | 0.96 [0.89, 1.00] n=27 | 1.00 [1.00, 1.00] n=67 | 1.00 [1.00, 1.00] n=13 | 1.00 [1.00, 1.00] n=13 | 0.88 [0.77, 1.00] n=13 | 0.28 [0.22, 0.34] n=13 | 0.85 [0.75, 0.95] n=40 | - n=67 | - n=67 | n=0 |
