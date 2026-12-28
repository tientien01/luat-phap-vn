# Eval report A41-dev-20261228T042414Z

- config: A41
- split: dev
- commit: ed993c2b3eee8bd5438ae26c5dc9ffcf274d917c
- dirty: True
- driver: answer-main
- writer: None
- chat_model: answer-main
- agent_prompt_version: agent-v10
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
- system: {'router_accuracy': 0.9565217391304348, 'agent_questions': 8, 'fallback_rate': 0.0, 'fallback_reasons': {}, 'infra_errors': 0, 'forced_finish_share': 0.0, 'blocked_numbers': 0, 'tool_steps_mean': 3.125, 'tool_errors': 4, 'failure_classes': {}, 'usd_total': 0.1436, 'usd_per_agent_question': 0.01185, 'latency': {'fast': {'p50': 0.125, 'p95': 1.198, 'n': 176}, 'agent': {'p50': 7.047, 'p95': 13.253, 'n': 8}}, 'agent_stages_mean': {'llm': 5.074, 'tool': 3.076, 'check': 0.002, 'fallback': 0.0}}

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.99 [0.96, 1.00] n=71 | 0.79 [0.74, 0.85] n=71 | 1.00 [1.00, 1.00] n=71 | 1.00 [1.00, 1.00] n=71 | 1.00 [1.00, 1.00] n=67 | 1.00 [1.00, 1.00] n=67 | 0.97 [0.94, 0.99] n=67 | 1.00 [1.00, 1.00] n=67 | - | - | - |
| B | 0.95 [0.88, 1.00] n=57 | 0.75 [0.67, 0.82] n=57 | 0.96 [0.91, 1.00] n=57 | 1.00 [1.00, 1.00] n=57 | 1.00 [1.00, 1.00] n=53 | 1.00 [1.00, 1.00] n=53 | 0.96 [0.92, 0.99] n=53 | 1.00 [1.00, 1.00] n=53 | - | - | - |
| C | - | - | - | - | - | - | - | - | - | - | - |
| D | - | 0.89 [0.78, 0.98] n=34 | 0.89 [0.77, 0.97] n=35 | 0.97 [0.91, 1.00] n=35 | 0.94 [0.86, 1.00] n=35 | 0.94 [0.86, 1.00] n=35 | 0.91 [0.83, 0.99] n=35 | 1.00 [1.00, 1.00] n=34 | - | - | - |
| E | - | - | - | 1.00 [1.00, 1.00] n=21 | - | - | - | 1.00 [1.00, 1.00] n=12 | - | - | - |
| F | - | - | - | - | - | - | - | - | - | - | - |
| colloquial | 1.00 [1.00, 1.00] n=24 | 0.80 [0.70, 0.90] n=30 | 1.00 [1.00, 1.00] n=30 | 1.00 [1.00, 1.00] n=37 | 1.00 [1.00, 1.00] n=30 | 1.00 [1.00, 1.00] n=30 | 0.97 [0.92, 1.00] n=30 | 1.00 [1.00, 1.00] n=37 | - | - | - |
| all | 0.97 [0.94, 0.99] n=128 | 0.80 [0.76, 0.84] n=162 | 0.96 [0.93, 0.99] n=163 | 0.99 [0.98, 1.00] n=184 | 0.99 [0.97, 1.00] n=155 | 0.99 [0.97, 1.00] n=155 | 0.95 [0.93, 0.98] n=155 | 1.00 [1.00, 1.00] n=166 | 0.95 [0.86, 1.00] n=184 | 1.00 [1.00, 1.00] n=184 | n=0 |
