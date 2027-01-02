# Eval report A41-distill-2-dev-20270102T022225Z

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
- system: {'router_accuracy': 1.0, 'agent_questions': 67, 'fallback_rate': 0.05970149253731343, 'fallback_reasons': {'rejected': 3, 'steps': 1}, 'infra_errors': 0, 'forced_finish_share': 0.08955223880597014, 'blocked_numbers': 7, 'tool_steps_mean': 4.134328358208955, 'tool_errors': 14, 'failure_classes': {'gold_not_in_candidates': 1, 'not_picked': 1, 'finish_rejected': 1}, 'usd_total': 1.2143, 'usd_per_agent_question': 0.01812, 'latency': {'fast': None, 'agent': {'p50': 4.218, 'p95': 8.797, 'n': 67}}, 'agent_stages_mean': {'llm': 3.591, 'tool': 0.206, 'check': 0.004, 'fallback': 0.24}}

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | total_fine_accuracy | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | - | - | - | - | - | - | - | - | - | - | - | - |
| B | - | - | - | - | - | - | - | - | - | - | - | - |
| C | 0.93 [0.81, 1.00] n=27 | 0.84 [0.77, 0.90] n=27 | 0.98 [0.94, 1.00] n=27 | 0.96 [0.89, 1.00] n=27 | 0.83 [0.50, 1.00] n=3 | 1.00 [1.00, 1.00] n=3 | 0.67 [0.50, 1.00] n=3 | 0.33 [0.20, 0.40] n=3 | - | - | - | - |
| D | - | - | - | - | - | - | - | - | - | - | - | - |
| E | - | - | - | - | - | - | - | - | - | - | - | - |
| F | - | - | - | 1.00 [1.00, 1.00] n=40 | 1.00 [1.00, 1.00] n=1 | 1.00 [1.00, 1.00] n=1 | 1.00 [1.00, 1.00] n=1 | 1.00 [1.00, 1.00] n=1 | 0.93 [0.85, 1.00] n=40 | - | - | - |
| colloquial | 0.83 [0.50, 1.00] n=6 | 0.86 [0.67, 1.00] n=6 | 1.00 [1.00, 1.00] n=6 | 1.00 [1.00, 1.00] n=27 | 1.00 [1.00, 1.00] n=1 | 1.00 [1.00, 1.00] n=1 | 1.00 [1.00, 1.00] n=1 | 0.20 [0.20, 0.20] n=1 | 1.00 [1.00, 1.00] n=21 | - | - | - |
| all | 0.93 [0.81, 1.00] n=27 | 0.84 [0.77, 0.90] n=27 | 0.98 [0.94, 1.00] n=27 | 0.99 [0.96, 1.00] n=67 | 0.88 [0.62, 1.00] n=4 | 1.00 [1.00, 1.00] n=4 | 0.75 [0.50, 1.00] n=4 | 0.50 [0.25, 0.85] n=4 | 0.93 [0.85, 1.00] n=40 | 0.00 [0.00, 0.00] n=67 | - n=67 | n=0 |
