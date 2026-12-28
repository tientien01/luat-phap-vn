# Eval report A41-dev-20261228T042700Z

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
- system: {'router_accuracy': 1.0, 'agent_questions': 27, 'fallback_rate': 0.037037037037037035, 'fallback_reasons': {'steps': 1}, 'infra_errors': 0, 'forced_finish_share': 0.2962962962962963, 'blocked_numbers': 1, 'tool_steps_mean': 5.777777777777778, 'tool_errors': 16, 'failure_classes': {}, 'usd_total': 0.545, 'usd_per_agent_question': 0.02018, 'latency': {'fast': None, 'agent': {'p50': 8.065, 'p95': 28.317, 'n': 27}}, 'agent_stages_mean': {'llm': 5.761, 'tool': 5.018, 'check': 0.003, 'fallback': 0.028}}

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | - | - | - | - | - | - | - | - | - | - | - |
| B | - | - | - | - | - | - | - | - | - | - | - |
| C | 0.96 [0.89, 1.00] n=27 | 0.84 [0.77, 0.90] n=27 | 1.00 [1.00, 1.00] n=27 | 1.00 [1.00, 1.00] n=27 | 1.00 [1.00, 1.00] n=1 | 1.00 [1.00, 1.00] n=1 | 1.00 [1.00, 1.00] n=1 | 0.20 [0.20, 0.20] n=1 | - | - | - |
| D | - | - | - | - | - | - | - | - | - | - | - |
| E | - | - | - | - | - | - | - | - | - | - | - |
| F | - | - | - | - | - | - | - | - | - | - | - |
| colloquial | 0.83 [0.50, 1.00] n=6 | 0.86 [0.69, 1.00] n=6 | 1.00 [1.00, 1.00] n=6 | 1.00 [1.00, 1.00] n=6 | 1.00 [1.00, 1.00] n=1 | 1.00 [1.00, 1.00] n=1 | 1.00 [1.00, 1.00] n=1 | 0.20 [0.20, 0.20] n=1 | - | - | - |
| all | 0.96 [0.89, 1.00] n=27 | 0.84 [0.77, 0.90] n=27 | 1.00 [1.00, 1.00] n=27 | 1.00 [1.00, 1.00] n=27 | 1.00 [1.00, 1.00] n=1 | 1.00 [1.00, 1.00] n=1 | 1.00 [1.00, 1.00] n=1 | 0.20 [0.20, 0.20] n=1 | - n=27 | - n=27 | n=0 |
