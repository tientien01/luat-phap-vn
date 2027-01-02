# Eval report A41-lupe-dev-20261228T111833Z

- config: A41-lupe
- split: dev
- commit: 3aad3c0f337784a9f6d6ad5a3e6b92142ab76380
- dirty: True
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
- system: {'router_accuracy': 1.0, 'agent_questions': 67, 'fallback_rate': 0.014925373134328358, 'fallback_reasons': {'steps': 1}, 'infra_errors': 0, 'forced_finish_share': 0.13432835820895522, 'blocked_numbers': 5, 'tool_steps_mean': 4.268656716417911, 'tool_errors': 14, 'failure_classes': {'gold_not_in_candidates': 1, 'not_picked': 2}, 'usd_total': 1.2154, 'usd_per_agent_question': 0.01814, 'latency': {'fast': None, 'agent': {'p50': 4.439, 'p95': 7.771, 'n': 67}}, 'agent_stages_mean': {'llm': 3.842, 'tool': 0.299, 'check': 0.005, 'fallback': 0.013}}

Cells: point [95% bootstrap CI] n.

| slice | fine_accuracy | citation_precision | citation_recall | refusal_correct | recall@5 | recall@10 | mrr | temporal_precision | total_fine_accuracy | refusal_precision | refusal_recall | empty_answers |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | - | - | - | - | - | - | - | - | - | - | - | - |
| B | - | - | - | - | - | - | - | - | - | - | - | - |
| C | 0.96 [0.89, 1.00] n=27 | 0.84 [0.77, 0.90] n=27 | 1.00 [1.00, 1.00] n=27 | 1.00 [1.00, 1.00] n=27 | 1.00 [1.00, 1.00] n=1 | 1.00 [1.00, 1.00] n=1 | 1.00 [1.00, 1.00] n=1 | 0.20 [0.20, 0.20] n=1 | - | - | - | - |
| D | - | - | - | - | - | - | - | - | - | - | - | - |
| E | - | - | - | - | - | - | - | - | - | - | - | - |
| F | - | - | - | 1.00 [1.00, 1.00] n=40 | - | - | - | - | 0.93 [0.85, 1.00] n=40 | - | - | - |
| colloquial | 0.83 [0.50, 1.00] n=6 | 0.86 [0.69, 1.00] n=6 | 1.00 [1.00, 1.00] n=6 | 1.00 [1.00, 1.00] n=27 | 1.00 [1.00, 1.00] n=1 | 1.00 [1.00, 1.00] n=1 | 1.00 [1.00, 1.00] n=1 | 0.20 [0.20, 0.20] n=1 | 1.00 [1.00, 1.00] n=21 | - | - | - |
| all | 0.96 [0.89, 1.00] n=27 | 0.84 [0.77, 0.90] n=27 | 1.00 [1.00, 1.00] n=27 | 1.00 [1.00, 1.00] n=67 | 1.00 [1.00, 1.00] n=1 | 1.00 [1.00, 1.00] n=1 | 1.00 [1.00, 1.00] n=1 | 0.20 [0.20, 0.20] n=1 | 0.93 [0.85, 1.00] n=40 | - n=67 | - n=67 | n=0 |
