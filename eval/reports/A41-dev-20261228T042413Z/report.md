# Eval report A41-dev-20261228T042413Z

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
- system: {'router_accuracy': 1.0, 'agent_questions': 40, 'fallback_rate': 0.05, 'fallback_reasons': {'rejected': 2}, 'infra_errors': 0, 'forced_finish_share': 0.0, 'blocked_numbers': 6, 'tool_steps_mean': 3.25, 'tool_errors': 0, 'failure_classes': {'gold_not_in_candidates': 1, 'not_picked': 2, 'finish_rejected': 2}, 'usd_total': 0.6461, 'usd_per_agent_question': 0.01615, 'latency': {'fast': None, 'agent': {'p50': 7.39, 'p95': 17.803, 'n': 40}}, 'agent_stages_mean': {'llm': 5.084, 'tool': 3.903, 'check': 0.007, 'fallback': 0.007}}

Cells: point [95% bootstrap CI] n.

| slice | total_fine_accuracy | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|
| A | - | - | - | - | - | - | - | - | - |
| B | - | - | - | - | - | - | - | - | - |
| C | - | - | - | - | - | - | - | - | - |
| D | - | - | - | - | - | - | - | - | - |
| E | - | - | - | - | - | - | - | - | - |
| F | 0.93 [0.82, 1.00] n=40 | 1.00 [1.00, 1.00] n=40 | 1.00 [1.00, 1.00] n=2 | 1.00 [1.00, 1.00] n=2 | 0.75 [0.50, 1.00] n=2 | 1.00 [1.00, 1.00] n=2 | - | - | - |
| colloquial | 0.95 [0.86, 1.00] n=21 | 1.00 [1.00, 1.00] n=21 | 1.00 [1.00, 1.00] n=1 | 1.00 [1.00, 1.00] n=1 | 0.50 [0.50, 0.50] n=1 | 1.00 [1.00, 1.00] n=1 | - | - | - |
| all | 0.93 [0.82, 1.00] n=40 | 1.00 [1.00, 1.00] n=40 | 1.00 [1.00, 1.00] n=2 | 1.00 [1.00, 1.00] n=2 | 0.75 [0.50, 1.00] n=2 | 1.00 [1.00, 1.00] n=2 | - n=40 | - n=40 | n=0 |
