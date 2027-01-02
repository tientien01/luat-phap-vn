# Eval report A41-distill-2-dev-20270102T022958Z

- config: A41-distill-2
- split: dev
- commit: f33908bf4900af5a0c43859e0de340aecd3702a0
- dirty: True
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
- system: {'router_accuracy': 0.9565217391304348, 'agent_questions': 8, 'fallback_rate': 0.0, 'fallback_reasons': {}, 'infra_errors': 0, 'forced_finish_share': 0.0, 'blocked_numbers': 0, 'tool_steps_mean': 3.125, 'tool_errors': 4, 'failure_classes': {}, 'usd_total': 0.6057, 'usd_per_agent_question': 0.01245, 'latency': {'fast': {'p50': 1.619, 'p95': 3.019, 'n': 176}, 'agent': {'p50': 3.704, 'p95': 4.738, 'n': 8}}, 'agent_stages_mean': {'llm': 3.135, 'tool': 0.174, 'check': 0.002, 'fallback': 0.0}}

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.97 [0.93, 1.00] n=71 | 0.77 [0.70, 0.83] n=71 | 1.00 [1.00, 1.00] n=71 | 1.00 [1.00, 1.00] n=71 | 1.00 [1.00, 1.00] n=67 | 1.00 [1.00, 1.00] n=67 | 0.97 [0.94, 0.99] n=67 | 1.00 [1.00, 1.00] n=67 | - | - | - |
| B | 0.96 [0.91, 1.00] n=57 | 0.78 [0.71, 0.85] n=57 | 0.98 [0.95, 1.00] n=57 | 1.00 [1.00, 1.00] n=57 | 1.00 [1.00, 1.00] n=53 | 1.00 [1.00, 1.00] n=53 | 0.97 [0.93, 1.00] n=53 | 1.00 [1.00, 1.00] n=53 | - | - | - |
| C | - | - | - | - | - | - | - | - | - | - | - |
| D | - | 0.85 [0.75, 0.94] n=34 | 0.91 [0.83, 1.00] n=35 | 0.97 [0.91, 1.00] n=35 | 0.94 [0.86, 1.00] n=35 | 0.94 [0.86, 1.00] n=35 | 0.87 [0.78, 0.97] n=35 | 1.00 [1.00, 1.00] n=34 | - | - | - |
| E | - | - | - | 1.00 [1.00, 1.00] n=21 | - | - | - | 1.00 [1.00, 1.00] n=12 | - | - | - |
| F | - | - | - | - | - | - | - | - | - | - | - |
| colloquial | 1.00 [1.00, 1.00] n=24 | 0.79 [0.70, 0.88] n=30 | 1.00 [1.00, 1.00] n=30 | 1.00 [1.00, 1.00] n=37 | 1.00 [1.00, 1.00] n=30 | 1.00 [1.00, 1.00] n=30 | 0.94 [0.87, 1.00] n=30 | 1.00 [1.00, 1.00] n=37 | - | - | - |
| all | 0.97 [0.94, 0.99] n=128 | 0.79 [0.75, 0.83] n=162 | 0.98 [0.95, 0.99] n=163 | 0.99 [0.98, 1.00] n=184 | 0.99 [0.97, 1.00] n=155 | 0.99 [0.97, 1.00] n=155 | 0.95 [0.92, 0.97] n=155 | 1.00 [1.00, 1.00] n=166 | 0.95 [0.86, 1.00] n=184 | 1.00 [1.00, 1.00] n=184 | n=0 |
