# Eval report A41-lupe-test-20270102T031155Z

- config: A41-lupe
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
- reranker: syntriq/lupe-multilingual-reranker-small@b61c95d623db5627c7839911f91b2c9542871de7#max1024#onnx-int8-pc
- refuse_below: 0.9
- unlike_below: 0.9
- rerank_pool: 10
- budget_steps: 8
- repeat: 1
- dataset: eval/data/luatgt-temporalqa-v3.jsonl
- dataset_sha256: 39a3f80e669a0306c588ea290aee5ddb540eeb5279320bbb7da7c50ac21bf2a6
- current: 2026-12-23
- resamples: 1000
- seed: 0
- system: {'router_accuracy': 1.0, 'agent_questions': 53, 'fallback_rate': 0.018867924528301886, 'fallback_reasons': {'rejected': 1}, 'infra_errors': 0, 'forced_finish_share': 0.018867924528301886, 'blocked_numbers': 7, 'tool_steps_mean': 3.69811320754717, 'tool_errors': 2, 'failure_classes': {'not_picked': 3, 'gold_not_in_candidates': 3, 'finish_rejected': 1}, 'usd_total': 1.4693, 'usd_per_agent_question': 0.01778, 'latency': {'fast': {'p50': 5.263, 'p95': 6.675, 'n': 92}, 'agent': {'p50': 8.683, 'p95': 11.399, 'n': 53}}, 'agent_stages_mean': {'llm': 4.44, 'tool': 2.389, 'check': 0.003, 'fallback': 0.066}}

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | total_fine_accuracy | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.97 [0.91, 1.00] n=35 | 0.74 [0.64, 0.82] n=35 | 0.97 [0.91, 1.00] n=35 | 1.00 [1.00, 1.00] n=35 | 0.94 [0.86, 1.00] n=35 | 0.94 [0.86, 1.00] n=35 | 0.87 [0.77, 0.96] n=35 | 1.00 [1.00, 1.00] n=35 | - | - | - | - |
| B | 1.00 [1.00, 1.00] n=28 | 0.84 [0.73, 0.93] n=28 | 0.96 [0.89, 1.00] n=28 | 1.00 [1.00, 1.00] n=28 | 0.96 [0.89, 1.00] n=28 | 0.96 [0.89, 1.00] n=28 | 0.96 [0.89, 1.00] n=28 | 1.00 [1.00, 1.00] n=28 | - | - | - | - |
| C | 0.92 [0.77, 1.00] n=13 | 0.83 [0.67, 0.98] n=13 | 0.96 [0.88, 1.00] n=13 | 1.00 [1.00, 1.00] n=13 | - | - | - | - | - | - | - | - |
| D | - | 0.85 [0.69, 1.00] n=18 | 0.89 [0.72, 1.00] n=18 | 1.00 [1.00, 1.00] n=18 | 1.00 [1.00, 1.00] n=18 | 1.00 [1.00, 1.00] n=18 | 1.00 [1.00, 1.00] n=18 | 1.00 [1.00, 1.00] n=18 | - | - | - | - |
| E | - | - | - | 1.00 [1.00, 1.00] n=11 | - | - | - | 1.00 [1.00, 1.00] n=4 | - | - | - | - |
| F | - | - | - | 0.97 [0.93, 1.00] n=40 | 0.50 [0.50, 0.50] n=1 | 0.50 [0.50, 0.50] n=1 | 1.00 [1.00, 1.00] n=1 | 1.00 [1.00, 1.00] n=1 | 0.82 [0.70, 0.95] n=40 | - | - | - |
| colloquial | 1.00 [1.00, 1.00] n=20 | 0.83 [0.72, 0.93] n=23 | 0.96 [0.87, 1.00] n=23 | 0.98 [0.93, 1.00] n=44 | 0.98 [0.93, 1.00] n=21 | 0.98 [0.93, 1.00] n=21 | 0.95 [0.88, 1.00] n=21 | 1.00 [1.00, 1.00] n=21 | 0.81 [0.62, 0.95] n=21 | - | - | - |
| all | 0.97 [0.93, 1.00] n=76 | 0.80 [0.74, 0.86] n=94 | 0.95 [0.91, 0.99] n=94 | 0.99 [0.98, 1.00] n=145 | 0.96 [0.91, 0.99] n=82 | 0.96 [0.91, 0.99] n=82 | 0.93 [0.88, 0.98] n=82 | 1.00 [1.00, 1.00] n=86 | 0.82 [0.70, 0.95] n=40 | 0.92 [0.75, 1.00] n=145 | 1.00 [1.00, 1.00] n=145 | n=0 |
