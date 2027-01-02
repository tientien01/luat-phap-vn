# Eval report A41-served-dev-20270102T041644Z

- config: A41-served
- split: dev
- commit: 42796bb7ed49cb878ac0e1790846a5cd830d7576
- dirty: True
- driver: answer-main
- writer: None
- chat_model: answer-main
- agent_prompt_version: agent-v10
- qu_prompt_version: qu-v2
- prefill_date: True
- force_finish: True
- reranker: syntriq/lupe-multilingual-reranker-small@b61c95d623db5627c7839911f91b2c9542871de7#max1024#onnx-int8-pc
- agent_reranker: BAAI/bge-reranker-v2-m3@953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e#max1024#onnx-int8
- refuse_below: 0.9
- unlike_below: 0.5
- rerank_pool: 10
- budget_steps: 8
- repeat: 1
- dataset: eval/data/luatgt-temporalqa-v3.jsonl
- dataset_sha256: 39a3f80e669a0306c588ea290aee5ddb540eeb5279320bbb7da7c50ac21bf2a6
- corpus_sha256: c0741a645ccd4717b0b39f4ceb1f7e86c71b917aa682fa2bfa505527dae25ed5
- violations_sha256: 4c7be383f8ca528e7d3dd4fa8732fc32758c10d9327971cbf6ef3000450dd229
- onnx: int8
- current: 2026-12-23
- resamples: 1000
- seed: 0
- system: {'router_accuracy': 0.9565217391304348, 'agent_questions': 8, 'fallback_rate': 0.0, 'fallback_reasons': {}, 'infra_errors': 0, 'forced_finish_share': 0.0, 'blocked_numbers': 0, 'tool_steps_mean': 3.125, 'tool_errors': 4, 'failure_classes': {}, 'usd_total': 0.0948, 'usd_per_agent_question': 0.01185, 'latency': {'fast': {'p50': 0.22, 'p95': 0.997, 'n': 176}, 'agent': {'p50': 0.118, 'p95': 0.606, 'n': 8}}, 'agent_stages_mean': {'llm': 0.002, 'tool': 0.217, 'check': 0.002, 'fallback': 0.0}}

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.99 [0.96, 1.00] n=71 | 0.77 [0.71, 0.84] n=71 | 1.00 [1.00, 1.00] n=71 | 1.00 [1.00, 1.00] n=71 | 1.00 [1.00, 1.00] n=67 | 1.00 [1.00, 1.00] n=67 | 0.95 [0.91, 0.98] n=67 | 1.00 [1.00, 1.00] n=67 | - | - | - |
| B | 0.96 [0.91, 1.00] n=57 | 0.76 [0.69, 0.83] n=57 | 0.98 [0.95, 1.00] n=57 | 1.00 [1.00, 1.00] n=57 | 1.00 [1.00, 1.00] n=53 | 1.00 [1.00, 1.00] n=53 | 0.92 [0.86, 0.97] n=53 | 1.00 [1.00, 1.00] n=53 | - | - | - |
| C | - | - | - | - | - | - | - | - | - | - | - |
| D | - | 0.88 [0.76, 0.97] n=34 | 0.89 [0.77, 0.97] n=35 | 0.97 [0.91, 1.00] n=35 | 0.94 [0.86, 1.00] n=35 | 0.94 [0.86, 1.00] n=35 | 0.89 [0.79, 0.97] n=35 | 1.00 [1.00, 1.00] n=34 | - | - | - |
| E | - | - | - | 1.00 [1.00, 1.00] n=21 | - | - | - | 1.00 [1.00, 1.00] n=12 | - | - | - |
| F | - | - | - | - | - | - | - | - | - | - | - |
| colloquial | 1.00 [1.00, 1.00] n=24 | 0.81 [0.72, 0.90] n=30 | 1.00 [1.00, 1.00] n=30 | 1.00 [1.00, 1.00] n=37 | 1.00 [1.00, 1.00] n=30 | 1.00 [1.00, 1.00] n=30 | 0.89 [0.79, 0.97] n=30 | 1.00 [1.00, 1.00] n=37 | - | - | - |
| all | 0.98 [0.95, 1.00] n=128 | 0.79 [0.75, 0.83] n=162 | 0.97 [0.94, 0.99] n=163 | 0.99 [0.98, 1.00] n=184 | 0.99 [0.97, 1.00] n=155 | 0.99 [0.97, 1.00] n=155 | 0.92 [0.89, 0.95] n=155 | 1.00 [1.00, 1.00] n=166 | 0.95 [0.86, 1.00] n=184 | 1.00 [1.00, 1.00] n=184 | n=0 |
