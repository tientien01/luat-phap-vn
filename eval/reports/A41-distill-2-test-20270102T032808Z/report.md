# Eval report A41-distill-2-test-20270102T032808Z

- config: A41-distill-2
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
- reranker: data/processed/rerank/kaggle/out/seed-2@5dffab004479581a258bf10f02cadffd2c9bbe5f#max1024#onnx-int8-pc
- refuse_below: 0.6
- unlike_below: 0.6
- rerank_pool: 10
- budget_steps: 8
- repeat: 1
- dataset: eval/data/luatgt-temporalqa-v3.jsonl
- dataset_sha256: 39a3f80e669a0306c588ea290aee5ddb540eeb5279320bbb7da7c50ac21bf2a6
- current: 2026-12-23
- resamples: 1000
- seed: 0
- system: {'router_accuracy': 1.0, 'agent_questions': 53, 'fallback_rate': 0.03773584905660377, 'fallback_reasons': {'rejected': 2}, 'infra_errors': 0, 'forced_finish_share': 0.018867924528301886, 'blocked_numbers': 8, 'tool_steps_mean': 3.811320754716981, 'tool_errors': 2, 'failure_classes': {'finish_rejected': 2, 'gold_not_in_candidates': 3, 'not_picked': 2}, 'usd_total': 1.4908, 'usd_per_agent_question': 0.01811, 'latency': {'fast': {'p50': 4.958, 'p95': 6.847, 'n': 92}, 'agent': {'p50': 9.055, 'p95': 12.804, 'n': 53}}, 'agent_stages_mean': {'llm': 4.491, 'tool': 2.784, 'check': 0.003, 'fallback': 0.281}}

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | total_fine_accuracy | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.97 [0.91, 1.00] n=35 | 0.81 [0.73, 0.88] n=34 | 0.97 [0.91, 1.00] n=35 | 0.97 [0.91, 1.00] n=35 | 0.94 [0.86, 1.00] n=35 | 0.94 [0.86, 1.00] n=35 | 0.93 [0.84, 1.00] n=35 | 1.00 [1.00, 1.00] n=35 | - | - | - | - |
| B | 1.00 [1.00, 1.00] n=28 | 0.82 [0.69, 0.93] n=28 | 0.93 [0.82, 1.00] n=28 | 1.00 [1.00, 1.00] n=28 | 0.96 [0.89, 1.00] n=28 | 0.96 [0.89, 1.00] n=28 | 0.96 [0.89, 1.00] n=28 | 1.00 [1.00, 1.00] n=28 | - | - | - | - |
| C | 0.92 [0.77, 1.00] n=13 | 0.81 [0.65, 0.96] n=13 | 0.96 [0.88, 1.00] n=13 | 1.00 [1.00, 1.00] n=13 | - | - | - | - | - | - | - | - |
| D | - | 0.85 [0.69, 1.00] n=18 | 0.89 [0.72, 1.00] n=18 | 1.00 [1.00, 1.00] n=18 | 1.00 [1.00, 1.00] n=18 | 1.00 [1.00, 1.00] n=18 | 0.97 [0.92, 1.00] n=18 | 1.00 [1.00, 1.00] n=18 | - | - | - | - |
| E | - | - | - | 1.00 [1.00, 1.00] n=11 | - | - | - | 1.00 [1.00, 1.00] n=4 | - | - | - | - |
| F | - | - | - | 0.97 [0.93, 1.00] n=40 | 0.58 [0.50, 0.67] n=2 | 0.58 [0.50, 0.67] n=2 | 0.75 [0.50, 1.00] n=2 | 1.00 [1.00, 1.00] n=2 | 0.82 [0.70, 0.93] n=40 | - | - | - |
| colloquial | 1.00 [1.00, 1.00] n=20 | 0.83 [0.72, 0.93] n=23 | 0.96 [0.87, 1.00] n=23 | 0.98 [0.93, 1.00] n=44 | 0.98 [0.93, 1.00] n=21 | 0.98 [0.93, 1.00] n=21 | 1.00 [1.00, 1.00] n=21 | 1.00 [1.00, 1.00] n=21 | 0.86 [0.67, 1.00] n=21 | - | - | - |
| all | 0.97 [0.93, 1.00] n=76 | 0.82 [0.76, 0.88] n=93 | 0.94 [0.89, 0.98] n=94 | 0.99 [0.97, 1.00] n=145 | 0.95 [0.90, 0.99] n=83 | 0.95 [0.90, 0.99] n=83 | 0.95 [0.89, 0.98] n=83 | 1.00 [1.00, 1.00] n=87 | 0.82 [0.70, 0.93] n=40 | 0.85 [0.64, 1.00] n=145 | 1.00 [1.00, 1.00] n=145 | n=0 |
