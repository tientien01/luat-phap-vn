# Eval report A41-test-20270102T025046Z

- config: A41
- split: test
- commit: ededb24eeb05f3d509f768f6144a66048ff165c5
- dirty: False
- driver: answer-main
- writer: None
- chat_model: answer-main
- agent_prompt_version: agent-v10
- qu_prompt_version: qu-v2
- prefill_date: True
- force_finish: True
- reranker: BAAI/bge-reranker-v2-m3@953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e#max1024#onnx-int8
- refuse_below: 0.5
- unlike_below: 0.5
- rerank_pool: 10
- budget_steps: 8
- repeat: 1
- dataset: eval/data/luatgt-temporalqa-v3.jsonl
- dataset_sha256: 39a3f80e669a0306c588ea290aee5ddb540eeb5279320bbb7da7c50ac21bf2a6
- current: 2026-12-23
- resamples: 1000
- seed: 0
- system: {'router_accuracy': 1.0, 'agent_questions': 53, 'fallback_rate': 0.05660377358490566, 'fallback_reasons': {'rejected': 3}, 'infra_errors': 0, 'forced_finish_share': 0.03773584905660377, 'blocked_numbers': 10, 'tool_steps_mean': 3.792452830188679, 'tool_errors': 4, 'failure_classes': {'not_picked': 4, 'gold_not_in_candidates': 3, 'finish_rejected': 2}, 'usd_total': 1.5311, 'usd_per_agent_question': 0.01887, 'latency': {'fast': {'p50': 6.673, 'p95': 11.594, 'n': 92}, 'agent': {'p50': 10.309, 'p95': 19.519, 'n': 53}}, 'agent_stages_mean': {'llm': 4.74, 'tool': 4.297, 'check': 0.003, 'fallback': 0.301}}

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | total_fine_accuracy | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.97 [0.91, 1.00] n=35 | 0.76 [0.67, 0.84] n=35 | 0.97 [0.91, 1.00] n=35 | 1.00 [1.00, 1.00] n=35 | 0.94 [0.86, 1.00] n=35 | 0.94 [0.86, 1.00] n=35 | 0.90 [0.80, 0.97] n=35 | 1.00 [1.00, 1.00] n=35 | - | - | - | - |
| B | 1.00 [1.00, 1.00] n=28 | 0.80 [0.67, 0.91] n=28 | 0.93 [0.82, 1.00] n=28 | 1.00 [1.00, 1.00] n=28 | 0.96 [0.89, 1.00] n=28 | 0.96 [0.89, 1.00] n=28 | 0.94 [0.83, 1.00] n=28 | 1.00 [1.00, 1.00] n=28 | - | - | - | - |
| C | 0.92 [0.77, 1.00] n=13 | 0.84 [0.68, 0.98] n=13 | 0.96 [0.88, 1.00] n=13 | 1.00 [1.00, 1.00] n=13 | 1.00 [1.00, 1.00] n=1 | 1.00 [1.00, 1.00] n=1 | 1.00 [1.00, 1.00] n=1 | 0.30 [0.30, 0.30] n=1 | - | - | - | - |
| D | - | 0.88 [0.74, 1.00] n=18 | 0.94 [0.83, 1.00] n=18 | 1.00 [1.00, 1.00] n=18 | 1.00 [1.00, 1.00] n=18 | 1.00 [1.00, 1.00] n=18 | 0.94 [0.86, 1.00] n=18 | 1.00 [1.00, 1.00] n=18 | - | - | - | - |
| E | - | - | - | 1.00 [1.00, 1.00] n=11 | - | - | - | 1.00 [1.00, 1.00] n=4 | - | - | - | - |
| F | - | - | - | 0.97 [0.93, 1.00] n=40 | 0.75 [0.50, 1.00] n=2 | 0.75 [0.50, 1.00] n=2 | 1.00 [1.00, 1.00] n=2 | 1.00 [1.00, 1.00] n=2 | 0.80 [0.68, 0.93] n=40 | - | - | - |
| colloquial | 1.00 [1.00, 1.00] n=20 | 0.82 [0.71, 0.91] n=23 | 1.00 [1.00, 1.00] n=23 | 0.98 [0.93, 1.00] n=44 | 0.98 [0.93, 1.00] n=22 | 0.98 [0.93, 1.00] n=22 | 0.95 [0.89, 1.00] n=22 | 1.00 [1.00, 1.00] n=22 | 0.86 [0.67, 1.00] n=21 | - | - | - |
| all | 0.97 [0.93, 1.00] n=76 | 0.80 [0.74, 0.86] n=94 | 0.95 [0.91, 0.99] n=94 | 0.99 [0.98, 1.00] n=145 | 0.96 [0.91, 0.99] n=84 | 0.96 [0.91, 0.99] n=84 | 0.93 [0.88, 0.97] n=84 | 0.99 [0.98, 1.00] n=88 | 0.80 [0.68, 0.93] n=40 | 0.92 [0.75, 1.00] n=145 | 1.00 [1.00, 1.00] n=145 | n=0 |
